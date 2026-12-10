import csv
import xml.etree.ElementTree as ET
from pathlib import Path


def clean_cdata(element) -> str:
  """Safely extracts and strips text from an XML element (including CDATA)."""
  if element is not None and element.text:
    return element.text.strip()
  return ""


def state_text(tag, container_name: str, state_name: str, operand: str = ".OUT") -> str:
  """Return the .Out state description from a State0s or State1s container."""
  container = tag.find(container_name)
  if container is None:
    return ""

  wanted = operand.upper()
  for state in container.findall(state_name):
    if state.get("Operand", "").upper() == wanted:
      return clean_cdata(state)
  return ""


TAG_NAME_FILTERS = {
  "1": "_FSL_",
  "2": "_FSH_",
  "3": "_PSL_",
  "4": "_PSH_",
  "5": "_LSL_",
  "6": "_LSH_",
  "10": None,
}
NAMED_TAG_FILTERS = ("_FSL_", "_FSH_", "_PSL_", "_PSH_", "_LSL_", "_LSH_")


def tag_name_matches(tag_name: str, name_filter: str | None) -> bool:
  """Return whether tag_name matches the selected name filter."""
  upper_name = tag_name.upper()
  if name_filter is None:
    return not any(token in upper_name for token in NAMED_TAG_FILTERS)
  return name_filter in upper_name


def parse_l5x_fsl_tags(l5x_path: str, output_csv_path: str, name_filter: str | None):
  tree = ET.parse(l5x_path)
  root = tree.getroot()

  # Navigate strictly to Controller -> Tags (Controller-scoped tags only)
  controller = root.find("Controller")
  if controller is None:
    print("Error: <Controller> element not found in L5X file.")
    return

  tags_container = controller.find("Tags")
  if tags_container is None:
    print("Error: Controller-scoped <Tags> element not found.")
    return

  extracted_rows = []

  for tag in tags_container.findall("Tag"):
    tag_name = tag.get("Name", "")
    data_type = tag.get("DataType", "")

    # Apply case-insensitive filters
    if (
        "P_DISCRETE_INPUT" in data_type.upper()
        and tag_name_matches(tag_name, name_filter)
    ):
      # 1. Extract Base Tag Description
      base_desc = clean_cdata(tag.find("Description"))

      # 2. Extract .Out state text from State0 / State1 extended properties
      state0_desc = state_text(tag, "State0s", "State0")
      state1_desc = state_text(tag, "State1s", "State1")

      extracted_rows.append({
          "Tag Name": tag_name,
          "Data Type": data_type,
          "Description": base_desc,
          ".Out State0": state0_desc,
          ".Out State1": state1_desc,
      })

  # Write results to CSV
  fieldnames = [
      "Tag Name",
      "Data Type",
      "Description",
      ".Out State0",
      ".Out State1",
  ]
  with open(output_csv_path, mode="w", newline="", encoding="utf-8-sig") as f:
    writer = csv.DictWriter(f, fieldnames=fieldnames)
    writer.writeheader()
    writer.writerows(extracted_rows)

  print(f"Done! Extracted {len(extracted_rows)} matching tags to '{output_csv_path}'.")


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


def choose_tag_name_filter() -> str | None:
  """Prompt until the user picks a tag-name filter."""
  print("\nSelect a tag name filter:\n")
  print("  1. _FSL_")
  print("  2. _FSH_")
  print("  3. _PSL_")
  print("  4. _PSH_")
  print("  5. _LSL_")
  print("  6. _LSH_")
  print("  10. all not matching list above")

  while True:
    choice = input("\nSelect a filter number: ").strip()
    if choice in TAG_NAME_FILTERS:
      return TAG_NAME_FILTERS[choice]
    print("Enter 1, 2, 3, 4, 5, 6, or 10.")


def output_csv_path(l5x_path: Path, name_filter: str | None) -> Path:
  """Build a CSV path next to the L5X file, named for the selected filter."""
  suffix = "OTHER" if name_filter is None else name_filter.strip("_")
  return l5x_path.with_name(f"{l5x_path.stem}_{suffix}.csv")


def show_welcome() -> None:
  """Explain the script and wait while the user places an L5X export."""
  downloads = Path.home() / "Downloads"
  print("PDI Tag State Names")
  print()
  print("This script reads a Studio 5000 .L5X controller export and writes a CSV")
  print("of controller-scoped P_DISCRETE_INPUT tags. You choose a tag-name filter,")
  print("then each match is saved with its description and .Out State0 and State1 text.")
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
  name_filter = choose_tag_name_filter()
  csv_path = output_csv_path(selected, name_filter)
  parse_l5x_fsl_tags(str(selected), str(csv_path), name_filter)


if __name__ == "__main__":
  main()
