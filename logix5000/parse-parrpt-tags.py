"""Export raP_Tec_ParRpt parameter and report values from an L5X file."""

import csv
import xml.etree.ElementTree as ET
from pathlib import Path


OBJECT_TYPES = {
    "1": ("DINT", "PSet_I"),
    "2": ("REAL", "PSet_R"),
    "3": ("STRING", "PSet_S"),
    "4": ("DINT", "PSet_E"),
}

FIELDNAMES = [
    "Tag Name",
    "Description",
    "Label",
    "Data Type",
    "Default Value",
    "Min",
    "Max",
    "Captured Value",
    "Current Value",
]


def clean_cdata(element) -> str:
  """Safely extracts and strips text from an XML element (including CDATA)."""
  if element is not None and element.text:
    return " ".join(element.text.split())
  return ""


def tag_label(tag) -> str:
  """Return the tag label from extended properties."""
  labels = tag.find("Labels")
  if labels is None:
    return ""
  for label in labels.findall("Label"):
    if not label.get("Operand"):
      return clean_cdata(label)
  return ""


def decode_logix_string(length: str, raw: str) -> str:
  """Decode an L5K string using its LEN and $hh escapes."""
  try:
    count = int(length)
  except ValueError:
    count = 0
  chars = []
  index = 0
  while index < len(raw) and len(chars) < max(count, 0):
    if raw[index] == "$" and index + 2 < len(raw):
      try:
        chars.append(chr(int(raw[index + 1:index + 3], 16)))
        index += 3
        continue
      except ValueError:
        pass
    chars.append(raw[index])
    index += 1
  return "".join(chars).rstrip("\x00")


def decode_decorated_string(raw: str) -> str:
  """Decode a decorated STRING value, including surrounding quotes and $hh escapes."""
  text = (raw or "").strip()
  if len(text) >= 2 and text[0] == "'" and text[-1] == "'":
    text = text[1:-1]
  chars = []
  index = 0
  while index < len(text):
    if text[index] == "$" and index + 2 < len(text):
      try:
        chars.append(chr(int(text[index + 1:index + 3], 16)))
        index += 3
        continue
      except ValueError:
        pass
    chars.append(text[index])
    index += 1
  return "".join(chars).rstrip("\x00")


def format_real(value: str) -> str:
  """Format a REAL value without scientific notation when it is a normal number."""
  try:
    number = float(value)
  except ValueError:
    return value
  text = f"{number:.8g}"
  return text


def tokenize_l5k(text: str) -> list[str]:
  """Split L5K instance data into values, keeping string contents intact."""
  tokens = []
  index = 0
  length = len(text)
  while index < length:
    char = text[index]
    if char.isspace() or char == ",":
      index += 1
      continue
    if char in "[]":
      tokens.append(char)
      index += 1
      continue
    if char == "'":
      index += 1
      chars = []
      while index < length:
        if text[index] == "'":
          index += 1
          break
        chars.append(text[index])
        index += 1
      tokens.append("".join(chars))
      continue
    end = index
    while end < length and text[end] not in ",[]" and not text[end].isspace():
      end += 1
    tokens.append(text[index:end])
    index = end
  return [token for token in tokens if token not in "[]"]


def decorated_members(tag) -> dict[str, str]:
  """Return decorated data members for a tag."""
  members = {}
  for data in tag.findall("Data"):
    if data.get("Format") != "Decorated":
      continue
    structure = data.find("Structure")
    if structure is None:
      continue
    for member in structure.findall("DataValueMember"):
      members[member.get("Name", "")] = member.get("Value", "")
  return members


def l5k_values(tag) -> list[str]:
  """Return tokenized L5K instance data for a tag."""
  for data in tag.findall("Data"):
    if data.get("Format") == "L5K":
      return tokenize_l5k(data.text or "")
  return []


def enum_labels(enum_tag) -> list[str]:
  """Return enumeration labels from a STRING[50] Cfg_Enum tag."""
  if enum_tag is None:
    return []
  labels = []
  for data in enum_tag.findall("Data"):
    if data.get("Format") != "Decorated":
      continue
    array = data.find("Array")
    if array is None:
      continue
    for element in array.findall("Element"):
      structure = element.find("Structure")
      if structure is None:
        labels.append("")
        continue
      length = 0
      text = ""
      for member in structure.findall("DataValueMember"):
        if member.get("Name") == "LEN":
          try:
            length = int(member.get("Value") or 0)
          except ValueError:
            length = 0
        elif member.get("Name") == "DATA":
          text = decode_decorated_string(member.text or "")
      labels.append(text[:length] if length else "")
  return labels


def format_enum(value: str, labels: list[str]) -> str:
  """Show an enumeration index and its label when the label is available."""
  try:
    index = int(float(value))
  except ValueError:
    return value
  if 0 <= index < len(labels):
    label = labels[index].strip()
    if label and label.lower() != "n/a":
      return f"{index} ({label})"
  return str(index)


def name_matches(tag_name: str) -> bool:
  """Return whether the tag name contains _PAR_ or _RPT_."""
  upper_name = tag_name.upper()
  return "_PAR_" in upper_name or "_RPT_" in upper_name


def parameter_row(tag, enum_tag, name_prefix: str = "") -> dict[str, str] | None:
  """Build one export row for a matching raP_Tec_ParRpt tag."""
  tag_name = tag.get("Name", "")
  if tag.get("DataType", "") != "raP_Tec_ParRpt" or not name_matches(tag_name):
    return None

  members = decorated_members(tag)
  values = l5k_values(tag)
  object_type = members.get("Sts_eObjType", "")
  data_type, member_name = OBJECT_TYPES.get(object_type, ("", ""))
  display_name = f"{name_prefix}{tag_name}"
  if member_name:
    display_name = f"{display_name}.{member_name}"

  default_value = ""
  minimum = ""
  maximum = ""
  captured_value = ""
  current_value = ""
  labels = enum_labels(enum_tag) if object_type == "4" else []

  if len(values) >= 53:
    if object_type == "1":
      default_value = values[52]
      minimum = members.get("Cfg_Min", "")
      maximum = members.get("Cfg_Max", "")
      captured_value = members.get("Val_Initial_I", "")
      current_value = values[25]
    elif object_type == "2":
      default_value = format_real(values[51])
      minimum = format_real(members.get("Cfg_Min_R", ""))
      maximum = format_real(members.get("Cfg_Max_R", ""))
      captured_value = format_real(members.get("Val_Initial_R", ""))
      current_value = format_real(values[36])
    elif object_type == "3":
      default_value = decode_logix_string(values[44], values[45])
      captured_value = decode_logix_string(values[42], values[43])
      current_value = decode_logix_string(values[38], values[39])
    elif object_type == "4":
      default_value = format_enum(values[24], labels)
      minimum = members.get("Cfg_Min", "")
      maximum = members.get("Cfg_Max", "")
      captured_value = format_enum(members.get("Val_Initial_E", ""), labels)
      current_value = format_enum(values[25], labels)

  return {
      "Tag Name": display_name,
      "Description": clean_cdata(tag.find("Description")),
      "Label": tag_label(tag),
      "Data Type": data_type,
      "Default Value": default_value,
      "Min": minimum,
      "Max": maximum,
      "Captured Value": captured_value,
      "Current Value": current_value,
  }


def collect_rows(tags_element, enum_lookup, name_prefix: str = "") -> list[dict[str, str]]:
  """Collect export rows from one Tags container."""
  rows = []
  if tags_element is None:
    return rows
  for tag in tags_element.findall("Tag"):
    row = parameter_row(tag, enum_lookup.get(tag.get("Name", "") + "_Cfg_Enum"), name_prefix)
    if row is not None:
      rows.append(row)
  return rows


def parse_parrpt_tags(l5x_path: str, output_csv_path: str) -> None:
  """Export matching parameter and report tags to a CSV file."""
  root = ET.parse(l5x_path).getroot()
  controller = root.find("Controller")
  if controller is None:
    print("Error: <Controller> element not found in L5X file.")
    return

  rows = []
  controller_tags = controller.find("Tags")
  if controller_tags is not None:
    enum_lookup = {tag.get("Name", ""): tag for tag in controller_tags.findall("Tag")}
    rows.extend(collect_rows(controller_tags, enum_lookup))

  programs = controller.find("Programs")
  if programs is not None:
    for program in programs.findall("Program"):
      program_tags = program.find("Tags")
      if program_tags is None:
        continue
      enum_lookup = {tag.get("Name", ""): tag for tag in program_tags.findall("Tag")}
      prefix = f"{program.get('Name', '')}."
      rows.extend(collect_rows(program_tags, enum_lookup, prefix))

  try:
    with open(output_csv_path, mode="w", newline="", encoding="utf-8-sig") as handle:
      writer = csv.DictWriter(handle, fieldnames=FIELDNAMES)
      writer.writeheader()
      writer.writerows(rows)
  except PermissionError:
    print(f"Cannot write '{output_csv_path}'. Close the file if it is open, then run the script again.")
    return

  print(f"Done! Extracted {len(rows)} matching tags to '{output_csv_path}'.")


def downloads_dir() -> Path:
  """Return the current user's Downloads folder."""
  folder = Path.home() / "Downloads"
  if not folder.is_dir():
    raise SystemExit(f"Downloads folder not found: {folder}")
  return folder


def find_l5x_files(folder: Path) -> list[Path]:
  """Return every .l5x file under folder, including subfolders."""
  matches = [
      path
      for path in folder.rglob("*")
      if path.is_file() and path.suffix.lower() == ".l5x"
  ]
  return sorted(matches, key=lambda path: str(path.relative_to(folder)).lower())


def choose_l5x_file(folder: Path, files: list[Path]) -> Path:
  """Prompt until the user picks one of the listed L5X files."""
  print(f"Found {len(files)} .l5x file(s) in {folder}:\n")
  for index, path in enumerate(files, start=1):
    print(f"  {index}. {path.relative_to(folder)}")

  while True:
    choice = input("\nSelect a file number: ").strip()
    if choice.isdigit() and 1 <= int(choice) <= len(files):
      return files[int(choice) - 1]
    print(f"Enter a number from 1 to {len(files)}.")


def output_csv_path(l5x_path: Path) -> Path:
  """Build a CSV path next to the L5X file, named <stem>_PAR_RPT.csv."""
  return l5x_path.with_name(f"{l5x_path.stem}_PAR_RPT.csv")


def show_welcome() -> None:
  """Explain the script and wait while the user places an L5X export."""
  downloads = Path.home() / "Downloads"
  print("Parameter and Report Tags")
  print()
  print("This script reads a Studio 5000 .L5X controller export and writes a CSV")
  print("of raP_Tec_ParRpt tags whose names contain _PAR_ or _RPT_.")
  print("Each row includes the tag name and value member, description, label,")
  print("data type, default value, minimum, maximum, captured value, and current value.")
  print()
  print("The .L5X file must be in your Downloads folder. Subfolders are included:")
  print(f"  {downloads}")
  print()
  print("Move or copy your .L5X file there now if it is not already.")
  print()
  input("Press <ENTER> to continue ...")


def main() -> None:
  show_welcome()
  folder = downloads_dir()
  files = find_l5x_files(folder)
  if not files:
    print(f"No .l5x files found in {folder}")
    return

  selected = choose_l5x_file(folder, files)
  parse_parrpt_tags(str(selected), str(output_csv_path(selected)))


if __name__ == "__main__":
  main()
