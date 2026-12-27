"""仅适配既有引用模板：单字母列、内联文本和公式；保留原 ZIP 的样式与校验规则。"""
import sys
from types import SimpleNamespace as NS
from xml.etree import ElementTree as ET
from xml.sax.saxutils import escape
from zipfile import ZipFile, ZIP_DEFLATED

NSHEET = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
ET.register_namespace("", NSHEET[1:-1])


def get_column_letter(i):
    if not 1 <= i <= 26:
        raise ValueError(i)
    return chr(64+i)


class Cell:
    def __init__(self, row, value=None):
        self.row = row
        self.value = value

    @property
    def value(self):
        return self._value

    @value.setter
    def value(self, value):
        self._value = value
        self.data_type = "f" if isinstance(value, str) and value.startswith("=") else "s"


class Sheet:
    def __init__(self, raw):
        root = ET.fromstring(raw)
        pane = root.find(".//{*}pane")
        self.freeze_panes = pane.get("topLeftCell") if pane is not None else None
        self.data_validations = NS(dataValidation=[
            NS(type=d.get("type"), sqref=d.get("sqref"), formula1=d.findtext("{*}formula1"),
               showErrorMessage=d.get("showErrorMessage") in ("1","true"))
            for d in root.findall(".//{*}dataValidation")])
        self.rows = []
        for row in root.find("{*}sheetData"):
            cells = []
            for c in row:
                col = ord(c.get("r")[0])-64
                while len(cells)<col:
                    cells.append(Cell(len(self.rows)+1))
                x = cells[-1]
                if c.find("{*}f") is not None:
                    x.value = "=" + c.findtext("{*}f")
                elif c.get("t") == "inlineStr":
                    x.value = c.findtext("{*}is/{*}t")
                    x.data_type = "s"
                elif c.get("t") == "e":
                    x.value = c.findtext("{*}v")
                    x.data_type = "e"
                else:
                    raise ValueError("模板外的单元格类型")
            self.rows.append(cells)

    @property
    def values(self):
        return (tuple(c.value for c in row) for row in self.rows)

    @property
    def max_row(self):
        return len(self.rows)

    def append(self, values):
        self.rows.append([Cell(self.max_row+1, x) for x in values])

    def cell(self, i, j):
        return self.rows[i-1][j-1]

    def __getitem__(self, key):
        return self.cell(int(key[1:]), ord(key[0])-64)

    def __setitem__(self, key, value):
        self[key].value = value

    def delete_rows(self, i):
        del self.rows[i-1]

    def xml(self, raw):
        # 只替换数据区域和范围，保留模板的其他 XML。
        import re
        parts = []
        for i, row in enumerate(self.rows, 1):
            parts.append(f'<row r="{i}">')
            for j, cell in enumerate(row, 1):
                if cell.value is None:
                    continue
                ref = get_column_letter(j)+str(i)
                v = escape(cell.value)
                if cell.data_type == "f":
                    parts.append(f'<c r="{ref}"><f>{v[1:]}</f></c>')
                elif cell.data_type == "e":
                    parts.append(f'<c r="{ref}" t="e"><v>{v}</v></c>')
                else:
                    parts.append(f'<c r="{ref}" t="inlineStr"><is><t xml:space="preserve">{v}</t></is></c>')
            parts.append("</row>")
        last = get_column_letter(max(map(len,self.rows)))+str(self.max_row)
        raw = re.sub(rb'<dimension ref="[^"]+"', f'<dimension ref="A1:{last}"'.encode(), raw)
        return re.sub(b"<sheetData>.*?</sheetData>", lambda m:
                      ("<sheetData>"+"".join(parts)+"</sheetData>").encode(), raw, flags=re.S)


class Book:
    def __init__(self, path):
        with ZipFile(path) as z:
            self.raw = {k:z.read(k) for k in z.namelist()}
        self.sheetnames = [n.get("name") for n in ET.fromstring(
            self.raw["xl/workbook.xml"]).find("{*}sheets")]
        self.worksheets = [Sheet(self.raw[f"xl/worksheets/sheet{i+1}.xml"])
                           for i in range(len(self.sheetnames))]
        self.active = self.worksheets[0]

    def __getitem__(self, name):
        return self.worksheets[self.sheetnames.index(name)]

    def save(self, path):
        with ZipFile(path, "w", ZIP_DEFLATED) as z:
            for name, raw in self.raw.items():
                if name == "xl/worksheets/sheet1.xml":
                    raw = self.active.xml(raw)
                z.writestr(name, raw)

    def close(self):
        pass


def load_workbook(path, read_only=False, data_only=False):
    if data_only:
        raise ValueError("不计算公式")
    return Book(path)


class DataValidation:
    def __init__(self, **kw):
        raise NotImplementedError("仅支持已有模板")


def install():
    mod = sys.modules[__name__]
    mod.utils = mod
    mod.exceptions = NS(InvalidFileException=ValueError)
    for name in ("openpyxl", "openpyxl.utils", "openpyxl.worksheet.datavalidation"):
        sys.modules[name] = mod
