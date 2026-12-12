"""Create the public comparison files from the reference table. No router backups are read."""
import csv
import re
import sys
import textwrap
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent
COLUMNS = ['#', 'Input', 'Column or section', 'Status', 'Implemented',
           'Remaining work or limits', 'Destination or XML key', 'index.html lines']
STATUS = {'Mapped in browser tests': 'Mapped', 'Partial XML mapping': 'Partial',
          'Unmapped': 'Unmapped', 'Separate export': 'Separate export'}
# Resolve entry points on every build so the comparison follows edits in the HTML.
ENTRY = {
    'aliases': 'function resolveMembers(', 'dnsmasq': "record(service+' > hosts'",
    'unbound': "record('unbound > acls'", 'interfaces': 'const dynamic6=',
    'filter': "for(const kind of ['filter','nat']){", 'dnshaper': 'function queueSettings(',
    'shaper': "for(const kind of ['dnshaper','shaper'])", 'openvpn': "record('openvpn > openvpn-'",
    'syslog': "record('syslog > '", 'system': "record('system > '+key",
    'ca': 'record(tag,tag===', 'cert': 'record(tag,tag===',
    'dhcrelay': "record(family===4?'dhcrelay'", 'dhcrelay6': "record(family===4?'dhcrelay'",
    'voucher': 'function supplementary(', 'rrddata': 'function supplementary(',
    'DHCP reservation': "check(!r.disabled,'disabled reservation')",
    'Firewall alias': 'function resolveMembers(', 'Kea IPv4': "record('dhcpd > * > staticmap'",
    'Kea IPv6': "record('dhcpdv6 > * > staticmap'", 'Unbound host': "record(service+' > hosts'",
    'Gateway': "record('gateways > gateway_item'", 'Static route': "record('staticroutes > route'",
    'CSV': 'const columns=names.map'
}


def comparison():
    code = (ROOT/'index.html').read_text(encoding='utf8').splitlines()

    def line(marker):
        return next(str(i) for i, text in enumerate(code,1) if marker in text)

    with (ROOT/'conversion-coverage.csv').open(encoding='utf8',newline='') as stream:
        data = list(csv.reader(stream))[1:]
    rows = []
    for num, (kind, name, req, output, key, status, desc) in enumerate(data,1):
        if kind == 'pfSense XML':
            info = re.split(r'(?<=\. )(?=Verify |Review |Check |Rebuild |Reconfigure |Archive |Other plugins |No live )',desc,maxsplit=1)
            done, todo = info[0].strip(), info[1] if len(info)>1 else 'Check against your target backup and service version.'
            marker = ENTRY.get(key,"record('"+key)
            lines = line(marker)
        else:
            done = desc if status!='Unmapped' else 'Field names and counts only'
            todo = desc if status=='Unmapped' else req+' · '+output
            lines = line('function csv(')+', '+line(ENTRY[kind])
        rows.append([num,kind,name,STATUS[status],done,todo,key,lines])
    return rows


def export(folder):
    from openpyxl import Workbook, load_workbook
    from openpyxl.styles import Alignment, Font, PatternFill
    from openpyxl.utils import get_column_letter
    folder.mkdir(parents=True,exist_ok=True)
    rows = comparison()
    with (folder/'Portshift-comparison.csv').open('w',encoding='utf-8-sig',newline='') as stream:
        csv.writer(stream).writerows([COLUMNS,*rows])
    book = Workbook()
    sheet = book.active
    sheet.title = 'Migration coverage'
    sheet.sheet_view.showGridLines = False
    counts = Counter(row[3] for row in rows)
    widths = [7,23,32,19,58,52,40,18]
    for i,width in enumerate(widths,1):
        sheet.column_dimensions[get_column_letter(i)].width=width
    for idx,heading in enumerate([
        'Portshift    /    pfSense to OPNsense    /    Migration coverage',
        f"{counts['Mapped']} supported CSV fields across 7 layouts    •    {counts['Partial']} partial XML sections    •    {counts['Separate export']} separate exports",
        'Counts describe supported input formats. Use the app’s field comparison to check an individual backup.'
    ],1):
        sheet.merge_cells(start_row=idx,start_column=1,end_row=idx,end_column=8)
        cell = sheet.cell(idx,1,heading)
        cell.font = Font(name='Calibri',size=16 if idx==1 else 11,b=True,color='FFFFFF')
        cell.fill = PatternFill('solid',fgColor='133452' if idx!=2 else '056A67')
        cell.alignment = Alignment(vertical='center',indent=1)
        sheet.row_dimensions[idx].height = 34 if idx==1 else 25
    colors = {'Mapped':('DCF4E7','12603C'),'Partial':('FFF0CF','805000'),
              'Separate export':('E7E4FF','413283'),'Unmapped':('FFE3DF','8B281D')}
    for r,record in enumerate([COLUMNS,*rows],4):
        height=1
        for c,v in enumerate(record,1):
            cell = sheet.cell(r,c,v)
            bg,fg = ('265472','FFFFFF') if r==4 else ('F1F6FA' if r%2 else 'FFFFFF','18334A')
            if c==4 and r>4:
                bg,fg=colors[v]
            cell.fill = PatternFill('solid',fgColor=bg)
            cell.font = Font(name='Calibri',size=11,b=r==4 or c==4,color=fg)
            cell.alignment = Alignment(vertical='center',wrap_text=True,indent=1)
            height=max(height,len(textwrap.wrap(str(v),max(3,int(widths[c-1]*.82)-3))))
        sheet.row_dimensions[r].height=max(34,16*height+10)
    sheet.freeze_panes='D5'
    sheet.auto_filter.ref='A4:H'+str(len(rows)+4)
    sheet.sheet_view.zoomScale=85
    path=folder/'Portshift-comparison.xlsx'
    book.save(path)
    verify=load_workbook(path,read_only=True)
    assert verify.active.max_row==len(rows)+4
    verify.close()
    print(dict(counts))


if __name__=='__main__':
    export(Path(sys.argv[1] if len(sys.argv)>1 else 'exports'))
