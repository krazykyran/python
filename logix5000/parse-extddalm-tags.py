"""Export extended alarm controller tags from an L5X file to an Excel workbook."""

import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path
from xml.sax.saxutils import escape


HEADERS = [
    "Tag Name",
    "Description",
    "Alarm Message",
    "Alarm Severity",
    "On Delay (s)",
    "Off Delay (s)",
    "Latched",
    "Acknowledge",
]

STYLE_DELAY = 2
STYLE_SEVERITY_YELLOW = 3
STYLE_SEVERITY_ORANGE = 4
STYLE_SEVERITY_RED = 5
STYLE_SEVERITY_PURPLE = 6


def clean_cdata(element) -> str:
  """Safely extracts and strips text from an XML element (including CDATA)."""
  if element is not None and element.text:
    return " ".join(element.text.split())
  return ""


def alarm_message(condition) -> str:
  """Return the custom alarm message text when one is configured."""
  if condition is None:
    return ""
  text = condition.find("./AlarmConfig/Messages/Message/Text")
  return clean_cdata(text)


def latch_status(condition) -> str:
  """Return Latched when a reset is required to clear the alarm, otherwise blank."""
  if condition is None:
    return ""
  return "Latched" if condition.get("Latched", "").lower() == "true" else ""


def acknowledge_status(condition) -> str:
  """Return Acknowledge when the alarm must be acknowledged, otherwise blank."""
  if condition is None:
    return ""
  return "Acknowledge" if condition.get("AckRequired", "").lower() == "true" else ""


def as_int(value: str):
  """Convert a numeric alarm attribute to an integer when possible."""
  try:
    return int(value)
  except (TypeError, ValueError):
    return value or ""


def delay_seconds(value: str):
  """Convert a delay in milliseconds to seconds, rounded to 2 decimal places."""
  try:
    return round(int(value) / 1000, 2)
  except (TypeError, ValueError):
    return value or ""


def severity_style(value) -> int | None:
  """Return the fill style for an alarm severity, or None when unshaded."""
  if not isinstance(value, int):
    return None
  if 1 <= value <= 250:
    return STYLE_SEVERITY_PURPLE
  if 251 <= value <= 500:
    return STYLE_SEVERITY_YELLOW
  if 501 <= value <= 750:
    return STYLE_SEVERITY_ORANGE
  if 751 <= value <= 1000:
    return STYLE_SEVERITY_RED
  return None


def name_matches(tag_name: str) -> bool:
  """Return whether the controller tag is an extended alarm tag."""
  upper_name = tag_name.upper()
  return "EXTDDALM" in upper_name or "EM_EXTDDALM" in upper_name


def collect_rows(controller) -> list[list]:
  """Collect extended alarm rows from controller-scoped tags."""
  tags_container = controller.find("Tags")
  if tags_container is None:
    return []

  rows = []
  for tag in tags_container.findall("Tag"):
    tag_name = tag.get("Name", "")
    if not name_matches(tag_name) or tag.get("DataType") != "raP_Opr_ExtddAlm":
      continue

    condition = tag.find("./AlarmConditions/AlarmCondition")
    rows.append([
        f"{tag_name}.Alm",
        clean_cdata(tag.find("Description")),
        alarm_message(condition),
        as_int(condition.get("Severity", "") if condition is not None else ""),
        delay_seconds(condition.get("OnDelay", "") if condition is not None else ""),
        delay_seconds(condition.get("OffDelay", "") if condition is not None else ""),
        latch_status(condition),
        acknowledge_status(condition),
    ])
  return rows


def column_letter(index: int) -> str:
  """Return the Excel column letter for a 1-based column index."""
  letters = ""
  while index:
    index, remainder = divmod(index - 1, 26)
    letters = chr(65 + remainder) + letters
  return letters


def cell_xml(row_index: int, column_index: int, value, header: bool = False, style_id: int | None = None) -> str:
  """Return one worksheet cell as inline text or a number."""
  reference = f"{column_letter(column_index)}{row_index}"
  if header:
    style_id = 1
  style = f' s="{style_id}"' if style_id is not None else ""
  if isinstance(value, (int, float)) and not isinstance(value, bool) and not header:
    return f'<c r="{reference}"{style}><v>{value}</v></c>'
  text = escape("" if value is None else str(value))
  return f'<c r="{reference}"{style} t="inlineStr"><is><t>{text}</t></is></c>'


def sheet_xml(rows: list[list]) -> str:
  """Build the worksheet XML for the alarm export."""
  sheet_rows = []
  header_cells = "".join(
      cell_xml(1, index, header, header=True)
      for index, header in enumerate(HEADERS, start=1)
  )
  sheet_rows.append(f'<row r="1">{header_cells}</row>')
  for row_index, row in enumerate(rows, start=2):
    cells = []
    for column_index, value in enumerate(row, start=1):
      style_id = None
      if column_index == 4:
        style_id = severity_style(value)
      elif column_index in (5, 6) and isinstance(value, (int, float)):
        style_id = STYLE_DELAY
      cells.append(cell_xml(row_index, column_index, value, style_id=style_id))
    sheet_rows.append(f'<row r="{row_index}">{"".join(cells)}</row>')

  last_row = max(len(rows) + 1, 1)
  last_column = column_letter(len(HEADERS))
  widths = [42, 42, 72, 16, 16, 16, 12, 14]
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
  """Write the alarm rows to an .xlsx workbook using the standard library."""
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
    <sheet name="ExtddAlm" sheetId="1" r:id="rId1"/>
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
  <numFmts count="1">
    <numFmt numFmtId="164" formatCode="0.00"/>
  </numFmts>
  <fonts count="2">
    <font><sz val="11"/><name val="Calibri"/></font>
    <font><b/><sz val="11"/><name val="Calibri"/></font>
  </fonts>
  <fills count="6">
    <fill><patternFill patternType="none"/></fill>
    <fill><patternFill patternType="gray125"/></fill>
    <fill><patternFill patternType="solid"><fgColor rgb="FFFFF2CC"/><bgColor rgb="FFFFF2CC"/></patternFill></fill>
    <fill><patternFill patternType="solid"><fgColor rgb="FFFCE4D6"/><bgColor rgb="FFFCE4D6"/></patternFill></fill>
    <fill><patternFill patternType="solid"><fgColor rgb="FFF8D0D0"/><bgColor rgb="FFF8D0D0"/></patternFill></fill>
    <fill><patternFill patternType="solid"><fgColor rgb="FFE6D9F2"/><bgColor rgb="FFE6D9F2"/></patternFill></fill>
  </fills>
  <borders count="1"><border/></borders>
  <cellStyleXfs count="1"><xf/></cellStyleXfs>
  <cellXfs count="7">
    <xf fontId="0" fillId="0" borderId="0"/>
    <xf fontId="1" fillId="0" borderId="0" applyFont="1"/>
    <xf fontId="0" fillId="0" borderId="0" numFmtId="164" applyNumberFormat="1"/>
    <xf fontId="0" fillId="2" borderId="0" applyFill="1"/>
    <xf fontId="0" fillId="3" borderId="0" applyFill="1"/>
    <xf fontId="0" fillId="4" borderId="0" applyFill="1"/>
    <xf fontId="0" fillId="5" borderId="0" applyFill="1"/>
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


def parse_extddalm_tags(l5x_path: str, output_xlsx_path: str) -> None:
  """Export matching extended alarm tags to an Excel workbook."""
  root = ET.parse(l5x_path).getroot()
  controller = root.find("Controller")
  if controller is None:
    print("Error: <Controller> element not found in L5X file.")
    return

  rows = collect_rows(controller)
  try:
    write_xlsx(Path(output_xlsx_path), rows)
  except PermissionError:
    print(f"Cannot write '{output_xlsx_path}'. Close the file if it is open, then run the script again.")
    return

  print(f"Done! Extracted {len(rows)} matching tags to '{output_xlsx_path}'.")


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


def output_xlsx_path(l5x_path: Path) -> Path:
  """Build an Excel path next to the L5X file, named <stem>_ExtddAlm.xlsx."""
  return l5x_path.with_name(f"{l5x_path.stem}_ExtddAlm.xlsx")


def show_welcome() -> None:
  """Explain the script and wait while the user places an L5X export."""
  downloads = Path.home() / "Downloads"
  print("Extended Alarm Tags")
  print()
  print("This script reads a Studio 5000 .L5X controller export and writes an Excel")
  print("workbook of controller tags whose names contain ExtddAlm.")
  print("Each row includes the tag name with the .Alm extension, description,")
  print("alarm message, alarm severity, on delay, off delay, Latched, and Acknowledge.")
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
  parse_extddalm_tags(str(selected), str(output_xlsx_path(selected)))


if __name__ == "__main__":
  main()
