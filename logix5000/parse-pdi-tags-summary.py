"""Print a report table of P_DISCRETE_INPUT tag counts for DRWTP_Program.L5X.

Counts use the tag-name filters defined in parse-pdi-tags.py. The .L5X file
is read from the current user's Downloads folder, including subfolders.
"""

import importlib.util
import xml.etree.ElementTree as ET
from pathlib import Path

TARGET_FILE_NAME = "DRWTP_Program.L5X"


def load_parser():
  """Load parse-pdi-tags.py so this summary uses the same filters."""
  parser_path = Path(__file__).resolve().parent / "parse-pdi-tags.py"
  spec = importlib.util.spec_from_file_location("parse_pdi_tags", parser_path)
  if spec is None or spec.loader is None:
    raise SystemExit(f"Unable to load {parser_path}")
  module = importlib.util.module_from_spec(spec)
  spec.loader.exec_module(module)
  return module


def find_target_file(parser) -> Path:
  """Return DRWTP_Program.L5X from the user's Downloads folder."""
  folder = parser.downloads_dir()
  matches = [
      path
      for path in parser.find_l5x_files(folder)
      if path.name.lower() == TARGET_FILE_NAME.lower()
  ]
  if not matches:
    raise SystemExit(f"{TARGET_FILE_NAME} was not found in {folder}")
  return matches[0]


def count_tags(parser, l5x_path: Path) -> tuple[int, list[tuple[str, str, int]]]:
  """Count controller-scoped P_DISCRETE_INPUT tags for each name filter."""
  tags = ET.parse(l5x_path).getroot().find("Controller").find("Tags").findall("Tag")
  names = [
      tag.get("Name", "")
      for tag in tags
      if "P_DISCRETE_INPUT" in tag.get("DataType", "").upper()
  ]
  rows = []
  for choice, name_filter in parser.TAG_NAME_FILTERS.items():
    label = "none of the above" if name_filter is None else name_filter
    count = sum(1 for name in names if parser.tag_name_matches(name, name_filter))
    rows.append((choice, label, count))
  return len(names), rows


def render_table(l5x_path: Path, discrete_input_count: int, rows: list[tuple[str, str, int]]) -> str:
  """Return the counts as a Markdown table."""
  lines = [
      f"Counts for controller-scoped P_DISCRETE_INPUT tags in {l5x_path.name}.",
      f"P_DISCRETE_INPUT tags: {discrete_input_count}",
      "",
      "| Filter | Tag name contains | Count |",
      "| --- | --- | --- |",
  ]
  for choice, label, count in rows:
    shown = label if label == "none of the above" else f"`{label}`"
    lines.append(f"| {choice} | {shown} | {count} |")
  total = sum(count for _, _, count in rows)
  lines.append(f"| | **Total** | **{total}** |")
  return "\n".join(lines)


def main() -> None:
  parser = load_parser()
  l5x_path = find_target_file(parser)
  discrete_input_count, rows = count_tags(parser, l5x_path)
  print(render_table(l5x_path, discrete_input_count, rows))


if __name__ == "__main__":
  main()
