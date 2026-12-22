"""Review Studio 5000 alarm exports and write an import-ready alarm XML file."""

import re
import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path
from xml.sax.saxutils import escape


HEADERS = [
    "Tag Name",
    "Description",
    "Alarm Message",
    "Updated Alarm Message",
    "Alarm Severity",
    "On Delay (s)",
    "Off Delay (s)",
    "Latched",
    "Acknowledge",
    "In Use",
]

STYLE_DELAY = 2
STYLE_SEVERITY_YELLOW = 3
STYLE_SEVERITY_ORANGE = 4
STYLE_SEVERITY_RED = 5
STYLE_SEVERITY_PURPLE = 6

ALARM_BLOCK = re.compile(r"^[ \t]*<Alarm\b.*?</Alarm>", re.MULTILINE | re.DOTALL)
ALARM_FILE_SUFFIX = "_alarms.xml"
IMPORT_FILE_SUFFIX = "_alarms_import.xml"
FILTER_TAG = re.compile(r"DRWTP_FIL_EM_000([1-6])_", re.IGNORECASE)
FILTER_TURBIDITY_TAG = re.compile(
    r"DRWTP_FIL_EM_000([1-6])_ExtddAlm_(20|22)(?:$|\.)",
    re.IGNORECASE,
)
FILTER_REPEAT = re.compile(
    r"Filter ([1-6]) Filter \1 (Stage 1 & 2 Flocculation Mixer Fault|Shutdown)"
)
POLYMER_TAG = re.compile(r"DRWTP_GCP_EM_000([1-6])_", re.IGNORECASE)
MESSAGE_CDATA = re.compile(r"(<Message><!\[CDATA\[)(.*?)(\]\]></Message>)", re.DOTALL)
MESSAGE_CORRECTIONS = {
    "DRWTP_GCP_EM_0004_ExtddAlm_05": "Filter 4 Polymer Dosing Dilution Water Unexpected Flow Detected",
    "DRWTP_WTP_EM_0001_ExtddAlm_05": "WTP Main Plant Abnormal Shutdown",
    "DRWTP_FCO_EM_0001_ExtddAlm_01": "Coagulant Water Sampling and Analysis Disabled",
}
REVIEWED_MESSAGES = {
    "DRWTP_FUV_OU_0001_ExtddAlm_00": "UV Disinfection UV1 Dose Low",
    "DRWTP_FUV_OU_0001_ExtddAlm_01": "UV Disinfection Shutdown UV1 Dose Low",
    "DRWTP_FUV_OU_0001_ExtddAlm_02": "UV Disinfection UV1 Reactor Flow High",
    "DRWTP_FUV_OU_0001_ExtddAlm_03": "UV Disinfection UV1 Flow Discrepancy",
    "DRWTP_FUV_OU_0001_ExtddAlm_04": "UV Disinfection UV2 Dose Low",
    "DRWTP_FUV_OU_0001_ExtddAlm_05": "UV Disinfection Shutdown UV2 Dose Low",
    "DRWTP_FUV_OU_0001_ExtddAlm_06": "UV Disinfection UV2 Reactor Flow High",
    "DRWTP_FUV_OU_0001_ExtddAlm_07": "UV Disinfection UV2 Flow Discrepancy",
    "DRWTP_FUV_OU_0001_ExtddAlm_08": "UV Disinfection UV3 Dose Low",
    "DRWTP_FUV_OU_0001_ExtddAlm_09": "UV Disinfection Shutdown UV3 Dose Low",
    "DRWTP_FUV_OU_0001_ExtddAlm_10": "UV Disinfection UV3 Reactor Flow High",
    "DRWTP_FUV_OU_0001_ExtddAlm_11": "UV Disinfection UV3 Flow Discrepancy",
    "DRWTP_FUV_OU_0001_ExtddAlm_12": "UV Disinfection UV4 Dose Low",
    "DRWTP_FUV_OU_0001_ExtddAlm_13": "UV Disinfection Shutdown UV4 Dose Low",
    "DRWTP_FUV_OU_0001_ExtddAlm_14": "UV Disinfection UV4 Reactor Flow High",
    "DRWTP_FUV_OU_0001_ExtddAlm_15": "UV Disinfection UV4 Flow Discrepancy",
    "DRWTP_FUV_OU_0001_ExtddAlm_16": "UV Disinfection No UV Reactors Available",
    "DRWTP_FUV_OU_0001_ExtddAlm_17": "UV Disinfection UV1 Unexpected Flow Detected",
    "DRWTP_FUV_OU_0001_ExtddAlm_18": "UV Disinfection UV2 Unexpected Flow Detected",
    "DRWTP_FUV_OU_0001_ExtddAlm_19": "UV Disinfection UV3 Unexpected Flow Detected",
    "DRWTP_FUV_OU_0001_ExtddAlm_20": "UV Disinfection UV4 Unexpected Flow Detected",
    "DRWTP_FBW_EM_0001_ExtddAlm_00": "Backwash Washwater Override Enabled",
    "DRWTP_FBW_EM_0001_ExtddAlm_01": "Backwash Air Scour Failed",
    "DRWTP_FBW_EM_0001_ExtddAlm_02": "Backwash System Unavailable",
    "DRWTP_FBW_EM_0001_ExtddAlm_03": "Backwash 2 or More Filter Backwash Queue Alarm",
    "DRWTP_FBW_EM_0001_ExtddAlm_04": "Backwash Disabled",
    "DRWTP_FBW_EM_0001_ExtddAlm_05": "Backwash HR Flow above Temp Target Trigger SP",
    "DRWTP_FBW_EM_0001_ExtddAlm_06": "Filter Backwash Control Valve 1 Fail to Close",
    "DRWTP_FBW_EM_0001_ExtddAlm_07": "Filter Backwash Control Valve 2 Fail to Close",
    "DRWTP_FBW_EM_0001_ExtddAlm_08": "Filter Backwash Control Valve 1 Failed to Open",
    "DRWTP_FBW_EM_0001_ExtddAlm_09": "Filter Backwash Control Valve 2 Failed to Open",
    "DRWTP_GCP_OU_0002_ExtddAlm_00": "Polymer Batching System Disabled",
    "DRWTP_GCP_OU_0002_ExtddAlm_01": "Polymer Batching PLC Comms Failed",
    "DRWTP_GCP_OU_0002_ExtddAlm_02": "Polymer Batching Preparation Alarm",
    "DRWTP_GCP_OU_0002_ExtddAlm_03": "Polymer Batching Powder Hopper Empty Level",
    "DRWTP_GCP_OU_0002_ExtddAlm_04": "Polymer Batching Emergency Stop",
    "DRWTP_GCP_OU_0002_ExtddAlm_05": "Polymer Batching Preparation Water Pressure Switch Fault",
    "DRWTP_FCA_OU_0001_ExtddAlm_00": "Compressed Air Compressor 1 Unavailable",
    "DRWTP_FCA_OU_0001_ExtddAlm_01": "Compressed Air Compressor 2 Unavailable",
    "DRWTP_FCA_OU_0001_ExtddAlm_02": "Compressed Air System Disabled",
    "DRWTP_FCA_OU_0001_ExtddAlm_03": "Compressed Air System Fault",
    "DRWTP_FUV_EM_0001_ExtddAlm_00": "Combined Filtered Water Sampling Equipment Module Not In Program Mode",
    "DRWTP_FUV_EM_0001_ExtddAlm_01": "Combined Filtered Water Sampling Disabled",
    "DRWTP_FUV_EM_0001_ExtddAlm_02": "Combined Filtered Water Sampling Turbidity Calibration Override",
    "DRWTP_FUV_EM_0001_ExtddAlm_03": "Combined Filtered Water Sampling UVT Calibration Override",
    "DRWTP_RWB_EM_0001_ExtddAlm_00": "Behana RW Sampling Equipment Module Not In Program Mode",
    "DRWTP_RWB_EM_0001_ExtddAlm_01": "Behana RW Sampling Disabled",
    "DRWTP_RWB_EM_0001_ExtddAlm_02": "Behana RW Sampling Turbidity Calibration Override",
    "DRWTP_RWB_EM_0001_ExtddAlm_03": "Behana RW Sampling UVT Calibration Override",
    "DRWTP_TLP_EM_0001_ExtddAlm_03": "Treated Water Storage Outlet Sampling QCP pH below Setpoint Alert",
    "DRWTP_TLP_EM_0001_ExtddAlm_04": "Treated Water Storage Outlet Sampling QCP pH below Setpoint Critical",
    "DRWTP_TLP_EM_0001_ExtddAlm_05": "Treated Water Storage Outlet Sampling QCP pH above Setpoint Alert",
    "DRWTP_TLP_EM_0001_ExtddAlm_06": "Treated Water Storage Outlet Sampling QCP pH above Setpoint Critica",
    "DRWTP_RWM_EM_0001_ExtddAlm_00": "Mulgrave RW Sampling Equipment Module Not In Program Mode",
    "DRWTP_RWM_EM_0001_ExtddAlm_01": "Mulgrave RW Sampling Disabled",
    "DRWTP_RWM_EM_0001_ExtddAlm_02": "Mulgrave RW Sampling Turbidity Calibration Override",
    "DRWTP_SUP_EM_0002_ExtddAlm_00": "Supernatant Sampling and Analysis Equipment Module Not in Program Mode",
    "DRWTP_SUP_EM_0002_ExtddAlm_01": "Supernatant Sampling and Analysis Disabled",
    "DRWTP_SUP_EM_0002_ExtddAlm_02": "Supernatant Sampling and Analysis Calibration Override",
    "DRWTP_CWS_EM_0001_ExtddAlm_02": "Clear Water Storage Outlet Valve Fail to Close",
    "DRWTP_CWS_EM_0001_ExtddAlm_03": "Clear Water Storage Outlet Valve Fail to Open",
    "DRWTP_GCA_EM_0003_ExtddAlm_00": "Coagulant Chemical Unloading Bay Equipment Module Not In Program Mode",
    "DRWTP_GCA_EM_0003_ExtddAlm_01": "Coagulant Unloading Equipment Module Not Running",
    "DRWTP_GCH_EM_0003_ExtddAlm_00": "Sodium Hypochlorite Unloading Equipment Module Not In Program Mode",
    "DRWTP_GCH_EM_0003_ExtddAlm_01": "Sodium Hypochlorite Unloading Equipment Module Not Running",
    "DRWTP_GCP_OU_0001_ExtddAlm_00": "Polymer Dosing System Disabled",
    "DRWTP_GCP_OU_0001_ExtddAlm_01": "Polymer Dosing Too Long in Manual",
    "DRWTP_TLP_EM_0003_ExtddAlm_00": "Treated Water Pumping Equipment Module Not In Program Mode",
    "DRWTP_TLP_EM_0003_ExtddAlm_01": "Treated Water Pumping Equipment Module Not Running",
    "DRWTP_FBA_OU_0001_ExtddAlm_00": "Air Scour No Blowers Available",
    "DRWTP_FRW_OU_0001_ExtddAlm_00": "No Recycle Pumps Available",
}


def clean_text(value: str | None) -> str:
  """Collapse whitespace in alarm text."""
  if not value:
    return ""
  return " ".join(value.split())


def alarm_message(alarm) -> str:
  """Return the configured alarm message text."""
  return clean_text(alarm.findtext("Message"))


def tag_name_from_input(alarm_input: str) -> str:
  """Return the tag name from an alarm Input path such as Tag.Sts."""
  if alarm_input.endswith(".Sts"):
    return alarm_input[:-4]
  return alarm_input


def clean_cdata(element) -> str:
  """Safely extract and strip text from an XML element, including CDATA."""
  if element is not None and element.text:
    return " ".join(element.text.split())
  return ""


def load_tag_descriptions(l5x_path: Path) -> dict[str, str]:
  """Return tag descriptions keyed by controller or program-scoped tag name."""
  root = ET.parse(l5x_path).getroot()
  controller = root.find("Controller")
  if controller is None:
    return {}

  descriptions = {}
  controller_tags = controller.find("Tags")
  if controller_tags is not None:
    for tag in controller_tags.findall("Tag"):
      descriptions[tag.get("Name", "")] = clean_cdata(tag.find("Description"))

  for program in controller.iter("Program"):
    program_name = program.get("Name", "")
    program_tags = program.find("Tags")
    if not program_name or program_tags is None:
      continue
    for tag in program_tags.findall("Tag"):
      tag_name = tag.get("Name", "")
      descriptions[f"\\{program_name}.{tag_name}"] = clean_cdata(tag.find("Description"))
  return descriptions


def name_matches(tag_name: str) -> bool:
  """Return whether the alarm belongs to an extended alarm tag."""
  return "_EXTDDALM_" in tag_name.upper()


def latch_status(alarm) -> str:
  """Return Latched when a reset is required to clear the alarm, otherwise blank."""
  return "Latched" if alarm.get("Latched", "").lower() == "true" else ""


def acknowledge_status(alarm) -> str:
  """Return Acknowledge when the alarm must be acknowledged, otherwise blank."""
  return "Acknowledge" if alarm.get("AckRequired", "").lower() == "true" else ""


def in_use_status(alarm) -> str:
  """Return Yes when the alarm is in use, otherwise No."""
  return "Yes" if alarm.get("Use", "").lower() == "true" else "No"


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


def reviewed_alarm_message(tag_name: str) -> str:
  """Return a reviewed alarm message for a controller or program-scoped tag."""
  message = REVIEWED_MESSAGES.get(tag_name)
  if message:
    return message
  if "." in tag_name:
    return REVIEWED_MESSAGES.get(tag_name.rsplit(".", 1)[-1], "")
  return ""


def expand_program_mode_message(message: str) -> str:
  """Expand EM to Equipment Module in program-mode alarm messages."""
  return message.replace("EM Not In Program Mode", "Equipment Module Not In Program Mode")


def expand_not_running_message(message: str) -> str:
  """Expand EM to Equipment Module in not-running alarm messages."""
  return message.replace("EM Not Running", "Equipment Module Not Running")


def expand_remaining_em_message(message: str) -> str:
  """Expand remaining EM abbreviations in alarm messages."""
  message = message.replace("EM Abnormal Shutdown", "Equipment Module Abnormal Shutdown")
  return message.replace("EM Disabled", "Equipment Module Disabled")


def expand_storage_message(message: str, tag_name: str = "") -> str:
  """Expand CWS and TWS abbreviations in alarm messages."""
  tag_key = tag_name.upper()
  if "DRWTP_GCS_" not in tag_key:
    message = re.sub(r"\bCWS\b", "Clear Water Storage", message)
  message = re.sub(r"\bTWS\b", "Treated Water Storage", message)
  outlet_prefix = "Treated Water Storage Outlet Sampling"
  sampling_prefix = "Treated Water Storage Sampling"
  if "DRWTP_TLP_EM_0001" in tag_key and message.startswith(sampling_prefix) and not message.startswith(outlet_prefix):
    message = outlet_prefix + message[len(sampling_prefix):]
  return message


def decode_ampersand_message(message: str) -> str:
  """Replace encoded ampersands in alarm messages with &."""
  while "&amp;" in message:
    message = message.replace("&amp;", "&")
  return message


def expand_calibration_message(message: str) -> str:
  """Expand Cal Override in existing alarm messages."""
  return message.replace("Cal Override", "Calibration Override")


def correct_behana_spelling(message: str) -> str:
  """Correct the Behanna spelling to Behana."""
  return message.replace("Behanna", "Behana")


def expand_rate_message(message: str) -> str:
  """Expand BW, LR, HR, and SP abbreviations in alarm messages."""
  message = re.sub(r"\bBW\b", "Backwash", message)
  message = re.sub(r"\bLR\b", "Low Rate", message)
  message = re.sub(r"\bHR\b", "High Rate", message)
  return re.sub(r"\bSP\b", "Setpoint", message)


def collapse_filter_repeat(message: str) -> str:
  """Remove the repeated Filter x prefix from two specific alarm messages."""
  return FILTER_REPEAT.sub(r"Filter \1 \2", message)


def normalize_alarm_message(message: str, tag_name: str = "") -> str:
  """Apply shared alarm-message amendments."""
  message = expand_rate_message(
      expand_calibration_message(
          correct_behana_spelling(collapse_filter_repeat(decode_ampersand_message(message)))
      )
  )
  return expand_storage_message(
      expand_remaining_em_message(
          expand_not_running_message(
              expand_program_mode_message(message)
          )
      ),
      tag_name,
  )


def filter_turbidity_message(tag_name: str) -> str:
  """Return the standard floated or filtered turbidity calibration message."""
  match = FILTER_TURBIDITY_TAG.search(tag_name)
  if match is None:
    return ""
  number, alarm = match.group(1), match.group(2)
  if alarm == "20":
    return f"Filter {number} Floated Turbidity Calibration Override"
  return f"Filter {number} Filtered Water Turbidity Calibration Override"


def proposed_alarm_message(tag_name: str, description: str, current_message: str) -> str:
  """Return a generated alarm message, or blank when the row should be left unchanged."""
  correction = MESSAGE_CORRECTIONS.get(tag_name)
  if correction is not None:
    return "" if current_message == correction else correction

  turbidity = filter_turbidity_message(tag_name)
  if turbidity:
    return "" if current_message == turbidity else turbidity

  if current_message:
    updated = normalize_alarm_message(current_message, tag_name)
    return "" if updated == current_message else updated

  if not description:
    return ""

  reviewed = reviewed_alarm_message(tag_name)
  if reviewed:
    return normalize_alarm_message(reviewed, tag_name)

  match = FILTER_TAG.search(tag_name)
  if match is not None:
    return normalize_alarm_message(f"Filter {match.group(1)} {description}", tag_name)

  match = POLYMER_TAG.search(tag_name)
  if match is not None:
    return normalize_alarm_message(f"Filter {match.group(1)} Polymer {description}", tag_name)
  return ""


def collect_rows(root, descriptions: dict[str, str] | None = None) -> list[list]:
  """Collect extended alarm rows from a Studio 5000 alarm export."""
  descriptions = descriptions or {}
  rows = []
  for alarm in root.findall("Alarm"):
    alarm_input = alarm.get("Input", "")
    tag_name = tag_name_from_input(alarm_input)
    if not name_matches(tag_name):
      continue

    current_message = alarm_message(alarm)
    description = descriptions.get(tag_name, "")
    rows.append([
        tag_name,
        description,
        current_message,
        proposed_alarm_message(tag_name, description, current_message),
        as_int(alarm.get("Severity", "")),
        delay_seconds(alarm.get("OnDelay", "")),
        delay_seconds(alarm.get("OffDelay", "")),
        latch_status(alarm),
        acknowledge_status(alarm),
        in_use_status(alarm),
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
  """Build the worksheet XML for the alarm review workbook."""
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
      if column_index == 5:
        style_id = severity_style(value)
      elif column_index in (6, 7) and isinstance(value, (int, float)):
        style_id = STYLE_DELAY
      cells.append(cell_xml(row_index, column_index, value, style_id=style_id))
    sheet_rows.append(f'<row r="{row_index}">{"".join(cells)}</row>')

  last_row = max(len(rows) + 1, 1)
  last_column = column_letter(len(HEADERS))
  widths = [42, 42, 56, 56, 16, 16, 16, 12, 14, 10]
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
    <sheet name="Alarms" sheetId="1" r:id="rId1"/>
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


def matching_alarm_blocks(xml_text: str) -> list[str]:
  """Return original Alarm XML blocks whose tag names contain _ExtddAlm_."""
  blocks = []
  for block in ALARM_BLOCK.findall(xml_text):
    input_match = re.search(r'\bInput="([^"]*)"', block)
    alarm_input = input_match.group(1) if input_match else ""
    if name_matches(tag_name_from_input(alarm_input)):
      blocks.append(block)
  return blocks


def cdata_text(value: str) -> str:
  """Return text that is safe to place inside a CDATA section."""
  return value.replace("]]>", "]]]]><![CDATA[>")


def apply_updated_message(block: str, updated_message: str) -> str:
  """Replace the alarm message CDATA when an updated message is available."""
  if not updated_message:
    return block
  return MESSAGE_CDATA.sub(
      lambda match: f"{match.group(1)}{cdata_text(updated_message)}{match.group(3)}",
      block,
      count=1,
  )


def write_import_xml(source_path: Path, output_path: Path, updates: dict[str, str] | None = None) -> int:
  """Write matching alarms to an import XML file, preserving the export format."""
  xml_text = source_path.read_text(encoding="utf-8")
  updates = updates or {}
  blocks = []
  for block in matching_alarm_blocks(xml_text):
    input_match = re.search(r'\bInput="([^"]*)"', block)
    alarm_input = input_match.group(1) if input_match else ""
    tag_name = tag_name_from_input(alarm_input)
    blocks.append(apply_updated_message(block, updates.get(tag_name, "")))
  collection_start = xml_text.find("<AlarmCollection")
  collection_end = xml_text.find(">", collection_start) if collection_start != -1 else -1
  if collection_end == -1:
    header = (
        '<?xml version="1.0" encoding="utf-8"?>\n'
        '<AlarmCollection xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance" '
        'xmlns:xsd="http://www.w3.org/2001/XMLSchema">\n'
    )
  else:
    header = xml_text[:collection_end + 1] + "\n"
  output_path.write_text(header + "\n".join(blocks) + "\n</AlarmCollection>\n", encoding="utf-8")
  return len(blocks)


def parse_alarms(xml_path: str, output_xlsx_path: str, output_xml_path: str, l5x_path: str | None = None) -> None:
  """Export matching alarms to Excel and write an import-ready XML file."""
  source_path = Path(xml_path)
  try:
    root = ET.parse(source_path).getroot()
  except ET.ParseError as error:
    print(f"Error: could not read alarm XML '{xml_path}': {error}")
    return

  if root.tag != "AlarmCollection":
    print("Error: <AlarmCollection> element not found in alarm XML file.")
    return

  descriptions = {}
  if l5x_path:
    try:
      descriptions = load_tag_descriptions(Path(l5x_path))
    except ET.ParseError as error:
      print(f"Error: could not read L5X file '{l5x_path}': {error}")
      return

  rows = collect_rows(root, descriptions)
  missing_descriptions = sum(1 for row in rows if not row[1])
  updates = {row[0]: row[3] for row in rows if row[3]}
  if l5x_path:
    print(f"Loaded descriptions from '{l5x_path}'.")
    if missing_descriptions:
      print(f"{missing_descriptions} matching alarm(s) have no description in the L5X file.")
  else:
    print("No .L5X file was selected, so the Description column will be blank.")
  print(f"Generated {len(updates)} updated alarm message(s).")
  try:
    write_xlsx(Path(output_xlsx_path), rows)
    imported = write_import_xml(source_path, Path(output_xml_path), updates)
  except PermissionError:
    print("Cannot write the output files. Close them if they are open, then run the script again.")
    return

  print(f"Done! Extracted {len(rows)} matching alarms to '{output_xlsx_path}'.")
  print(f"Wrote {imported} alarms to '{output_xml_path}'.")


def downloads_dir() -> Path:
  """Return the current user's Downloads folder."""
  folder = Path.home() / "Downloads"
  if not folder.is_dir():
    raise SystemExit(f"Downloads folder not found: {folder}")
  return folder


def find_alarm_files(folder: Path) -> list[Path]:
  """Return every <projectname>_Alarms.xml file under folder, including subfolders."""
  matches = [
      path
      for path in folder.rglob("*")
      if path.is_file()
      and path.name.lower().endswith(ALARM_FILE_SUFFIX)
      and not path.name.lower().endswith(IMPORT_FILE_SUFFIX)
  ]
  return sorted(matches, key=lambda path: str(path.relative_to(folder)).lower())


def find_l5x_files(folder: Path) -> list[Path]:
  """Return every .l5x file under folder, including subfolders."""
  matches = [
      path
      for path in folder.rglob("*")
      if path.is_file() and path.suffix.lower() == ".l5x"
  ]
  return sorted(matches, key=lambda path: str(path.relative_to(folder)).lower())


def choose_file(folder: Path, files: list[Path], label: str) -> Path:
  """Prompt until the user picks one of the listed files."""
  print(f"Found {len(files)} {label} in {folder}:\n")
  for index, path in enumerate(files, start=1):
    print(f"  {index}. {path.relative_to(folder)}")

  while True:
    choice = input("\nSelect a file number: ").strip()
    if choice.isdigit() and 1 <= int(choice) <= len(files):
      return files[int(choice) - 1]
    print(f"Enter a number from 1 to {len(files)}.")


def output_xlsx_path(xml_path: Path) -> Path:
  """Build an Excel path next to the alarm XML file, named <stem>.xlsx."""
  return xml_path.with_suffix(".xlsx")


def output_import_xml_path(xml_path: Path) -> Path:
  """Build an import XML path named <stem>_Import.xml."""
  return xml_path.with_name(f"{xml_path.stem}_Import.xml")


def show_welcome() -> None:
  """Explain the script and wait while the user places an alarm export."""
  downloads = Path.home() / "Downloads"
  print("Studio 5000 Alarms")
  print()
  print("This script reads a Studio 5000 alarm export named <projectname>_Alarms.xml")
  print("and writes a review workbook of alarms whose tag names contain _ExtddAlm_.")
  print("Each row includes the tag name, description, current alarm message,")
  print("updated alarm message, severity, on delay, off delay, Latched, Acknowledge,")
  print("and whether the alarm is in use.")
  print("For DRWTP_FIL_EM_0001 to DRWTP_FIL_EM_0006 tags with no alarm message,")
  print("the updated message is Filter x followed by the description.")
  print("For DRWTP_GCP_EM_0001 to DRWTP_GCP_EM_0006 tags with no alarm message,")
  print("the updated message is Filter x Polymer followed by the description.")
  print("Reviewed transforms also fill the remaining blank extended alarm messages.")
  print("Alarm messages that contain EM Not In Program Mode are expanded to")
  print("Equipment Module Not In Program Mode.")
  print("Alarm messages that contain EM Not Running are expanded to")
  print("Equipment Module Not Running.")
  print("WTP Main Plant Abnormal Shutdown omits Equipment Module.")
  print("Coagulant Water Sampling and Analysis Disabled is used for")
  print("DRWTP_FCO_EM_0001_ExtddAlm_01.")
  print("Alarm messages that contain CWS are expanded to Clear Water Storage.")
  print("Sodium hydroxide alarm messages keep CWS.")
  print("DRWTP_TLP_EM_0001 alarm messages start with Treated Water Storage Outlet Sampling.")
  print("Filter x Filter x Stage 1 & 2 Flocculation Mixer Fault is reworded to")
  print("Filter x Stage 1 & 2 Flocculation Mixer Fault.")
  print("Filter x Filter x Shutdown is reworded to Filter x Shutdown.")
  print("Alarm messages that contain Cal Override are expanded to Calibration Override.")
  print("Behanna is corrected to Behana.")
  print("BW, LR, HR, and SP are expanded to Backwash, Low Rate, High Rate, and Setpoint.")
  print("Filter x ExtddAlm_20 is Filter x Floated Turbidity Calibration Override.")
  print("Filter x ExtddAlm_22 is Filter x Filtered Water Turbidity Calibration Override.")
  print("Alarm messages that contain &amp; are corrected to use &.")
  print("Descriptions are read from a Studio 5000 .L5X export.")
  print("It also writes an import XML file named <projectname>_Alarms_Import.xml.")
  print()
  print("The alarm XML and .L5X files must be in your Downloads folder. Subfolders are included:")
  print(f"  {downloads}")
  print()
  print("Move or copy those files there now if they are not already.")
  print()
  input("Press <ENTER> to continue ...")


def main() -> None:
  show_welcome()
  folder = downloads_dir()
  files = find_alarm_files(folder)
  if not files:
    print(f"No <projectname>_Alarms.xml files found in {folder}")
    return

  selected = choose_file(folder, files, "alarm XML file(s)")
  l5x_files = find_l5x_files(folder)
  selected_l5x = None
  if l5x_files:
    print()
    selected_l5x = choose_file(folder, l5x_files, ".l5x file(s)")
  else:
    print(f"\nNo .l5x files found in {folder}. Description values will be blank.")

  parse_alarms(
      str(selected),
      str(output_xlsx_path(selected)),
      str(output_import_xml_path(selected)),
      str(selected_l5x) if selected_l5x else None,
  )


if __name__ == "__main__":
  main()
