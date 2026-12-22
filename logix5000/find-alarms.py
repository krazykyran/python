"""Find uses of a tag's .@Alarms component in a Studio 5000 L5X export."""

import re
import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path
from xml.sax.saxutils import escape


HEADERS = [
    "Tag Reference",
    "Program",
    "Routine",
    "Location",
    "Logic Text",
]

ALARM_MEMBER = re.compile(
    r"(?:\\?[A-Za-z_][\w]*\.)?[A-Za-z_][\w]*(?:\[[^\]]+\])?\.@Alarms?(?:\.[A-Za-z_][\w]*)*",
    re.IGNORECASE,
)


def clean_text(value: str) -> str:
  """Collapse whitespace in logic text."""
  return " ".join((value or "").split())


def split_tag_query(query: str) -> tuple[str, str]:
  """Return an optional program name and the tag name from the user query."""
  text = query.strip()
  alarm_at = text.lower().find(".@alarm")
  if alarm_at >= 0:
    text = text[:alarm_at]
  program = ""
  if text.startswith("\\") and "." in text:
    program, text = text[1:].split(".", 1)
  return program, text


def reference_matches(reference: str, program: str, tag_name: str, routine_program: str) -> bool:
  """Return True when a .@Alarms reference belongs to the requested tag."""
  if not tag_name:
    return True

  body = reference
  ref_program = ""
  if body.startswith("\\"):
    body = body[1:]
    if "." in body:
      ref_program, body = body.split(".", 1)

  tag_part = body.split(".@", 1)[0]
  tag_part = re.sub(r"\[[^\]]+\]$", "", tag_part)
  if tag_part.lower() != tag_name.lower():
    return False
  if not program:
    return True
  if ref_program:
    return ref_program.lower() == program.lower()
  return routine_program.lower() == program.lower()


def routine_texts(routine) -> list[tuple[str, str]]:
  """Return location labels and searchable text from one readable routine."""
  items = []
  routine_type = (routine.get("Type") or "").upper()

  if routine_type == "RLL":
    for rung in routine.findall("./RLLContent/Rung"):
      number = rung.get("Number", "")
      comment = clean_text("".join(rung.find("Comment").itertext()) if rung.find("Comment") is not None else "")
      text = clean_text("".join(rung.find("Text").itertext()) if rung.find("Text") is not None else "")
      combined = " ".join(part for part in (comment, text) if part)
      if combined:
        items.append((f"Rung {number}", combined))
    return items

  if routine_type == "ST":
    for line in routine.findall("./STContent/Line"):
      text = clean_text("".join(line.itertext()))
      if text:
        items.append((f"Line {line.get('Number', '')}", text))
    return items

  for element in routine.iter():
    operand = element.get("Operand")
    if operand:
      items.append((element.tag, clean_text(operand)))
    if element.text and element.text.strip() and element.tag not in {"Description", "Comment"}:
      text = clean_text(element.text)
      if text:
        items.append((element.tag, text))
  return items


def collect_uses(root, program: str, tag_name: str) -> tuple[list[list], int, int]:
  """Collect .@Alarms uses, plus counts of readable and encoded routines."""
  rows = []
  readable = 0
  encoded = len(root.findall(".//EncodedData[@EncodedType='Routine']"))

  containers = []
  for item in root.findall(".//Program"):
    containers.append((item.get("Name", ""), item))
  for item in root.findall(".//AddOnInstructionDefinition"):
    containers.append((item.get("Name", ""), item))

  for container_name, container in containers:
    for routine in container.findall("./Routines/Routine"):
      readable += 1
      routine_name = routine.get("Name", "")
      for location, text in routine_texts(routine):
        for match in ALARM_MEMBER.finditer(text):
          reference = match.group(0)
          if reference_matches(reference, program, tag_name, container_name):
            rows.append([reference, container_name, routine_name, location, text])
  return rows, readable, encoded


def column_letter(index: int) -> str:
  """Return the Excel column letter for a 1-based column index."""
  letters = ""
  while index:
    index, remainder = divmod(index - 1, 26)
    letters = chr(65 + remainder) + letters
  return letters


def cell_xml(row_index: int, column_index: int, value, header: bool = False) -> str:
  """Return one worksheet cell as inline text."""
  reference = f"{column_letter(column_index)}{row_index}"
  style = ' s="1"' if header else ""
  text = escape("" if value is None else str(value))
  return f'<c r="{reference}"{style} t="inlineStr"><is><t>{text}</t></is></c>'


def sheet_xml(rows: list[list]) -> str:
  """Build the worksheet XML for the alarm-use workbook."""
  sheet_rows = []
  header_cells = "".join(
      cell_xml(1, index, header, header=True)
      for index, header in enumerate(HEADERS, start=1)
  )
  sheet_rows.append(f'<row r="1">{header_cells}</row>')
  for row_index, row in enumerate(rows, start=2):
    cells = "".join(
        cell_xml(row_index, column_index, value)
        for column_index, value in enumerate(row, start=1)
    )
    sheet_rows.append(f'<row r="{row_index}">{cells}</row>')

  last_row = max(len(rows) + 1, 1)
  last_column = column_letter(len(HEADERS))
  widths = [48, 24, 28, 16, 80]
  cols = "".join(
      f'<col min="{index}" max="{index}" width="{width}" customWidth="1"/>'
      for index, width in enumerate(widths, start=1)
  )
  return (
      '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
      '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
      '<sheetViews><sheetView workbookViewId="0">'
      '<pane ySplit="1" topLeftCell="A2" activePane="bottomLeft" state="frozen"/>'
      '</sheetView></sheetViews>'
      f"<cols>{cols}</cols>"
      f'<sheetData>{"".join(sheet_rows)}</sheetData>'
      f'<autoFilter ref="A1:{last_column}{last_row}"/>'
      "</worksheet>"
  )


def write_xlsx(output_path: Path, rows: list[list]) -> None:
  """Write the alarm-use rows to an .xlsx workbook using the standard library."""
  content_types = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">
  <Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>
  <Default Extension="xml" ContentType="application/xml"/>
  <Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>
  <Override PartName="/xl/worksheets/sheet1.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>
  <Override PartName="/xl/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.styles+xml"/>
</Types>
"""
  rels = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
  <Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/>
</Relationships>
"""
  workbook = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">
  <sheets>
    <sheet name="Alarm Uses" sheetId="1" r:id="rId1"/>
  </sheets>
</workbook>
"""
  workbook_rels = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
  <Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet1.xml"/>
  <Relationship Id="rId2" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/>
</Relationships>
"""
  styles = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<styleSheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">
  <fonts count="2">
    <font><sz val="11"/><name val="Calibri"/></font>
    <font><b/><sz val="11"/><name val="Calibri"/></font>
  </fonts>
  <fills count="2">
    <fill><patternFill patternType="none"/></fill>
    <fill><patternFill patternType="gray125"/></fill>
  </fills>
  <borders count="1"><border/></borders>
  <cellStyleXfs count="1"><xf/></cellStyleXfs>
  <cellXfs count="2">
    <xf fontId="0" fillId="0" borderId="0"/>
    <xf fontId="1" fillId="0" borderId="0" applyFont="1"/>
  </cellXfs>
</styleSheet>
"""
  with zipfile.ZipFile(output_path, "w", compression=zipfile.ZIP_DEFLATED) as workbook_zip:
    workbook_zip.writestr("[Content_Types].xml", content_types)
    workbook_zip.writestr("_rels/.rels", rels)
    workbook_zip.writestr("xl/workbook.xml", workbook)
    workbook_zip.writestr("xl/_rels/workbook.xml.rels", workbook_rels)
    workbook_zip.writestr("xl/styles.xml", styles)
    workbook_zip.writestr("xl/worksheets/sheet1.xml", sheet_xml(rows))


def output_xlsx_path(l5x_path: Path) -> Path:
  """Build an Excel path next to the L5X file, named <stem>_AlarmUses.xlsx."""
  return l5x_path.with_name(f"{l5x_path.stem}_AlarmUses.xlsx")


def find_alarm_uses(l5x_path: str, query: str, output_xlsx_path: str) -> None:
  """Search one L5X file and write the matching .@Alarms uses."""
  source_path = Path(l5x_path)
  try:
    root = ET.parse(source_path).getroot()
  except ET.ParseError as error:
    print(f"Error: could not read L5X file '{l5x_path}': {error}")
    return

  program, tag_name = split_tag_query(query)
  rows, readable, encoded = collect_uses(root, program, tag_name)

  if readable == 0 and encoded:
    print(f"This L5X has {encoded} encoded routine(s) and no readable logic.")
    print("Export the program again without encoding source-protected content,")
    print("then run this script on that L5X file.")
    return

  if encoded:
    print(f"{encoded} encoded routine(s) were skipped because their logic is not readable.")

  label = tag_name or "any tag"
  if program:
    label = f"\\{program}.{label}"
  print(f"Found {len(rows)} .@Alarms use(s) for {label}.")
  for row in rows:
    print(f"  {row[1]} / {row[2]} / {row[3]}: {row[0]}")

  try:
    write_xlsx(Path(output_xlsx_path), rows)
  except PermissionError:
    print(f"Cannot write '{output_xlsx_path}'. Close the file if it is open, then run the script again.")
    return
  print(f"Wrote {len(rows)} row(s) to '{output_xlsx_path}'.")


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


def show_welcome() -> None:
  """Explain the script and wait while the user places an L5X export."""
  downloads = Path.home() / "Downloads"
  print("Alarm Component Uses")
  print()
  print("This script reads a Studio 5000 .L5X export and finds logic that uses")
  print("a tag's .@Alarms component. Studio 5000 Find does not locate these references.")
  print("Enter a tag name such as DRWTP_FIL_EM_0001, or press Enter to list every use.")
  print("The L5X must contain readable routine logic. An export that encodes")
  print("source-protected routines cannot be searched.")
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
  print()
  query = input("Tag name (Enter for every .@Alarms use): ").strip()
  find_alarm_uses(str(selected), query, str(output_xlsx_path(selected)))


if __name__ == "__main__":
  main()
