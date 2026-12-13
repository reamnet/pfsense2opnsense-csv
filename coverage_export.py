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
EXAMPLES = {
    'DHCP reservation': 'dnsmasq.csv', 'Firewall alias': 'aliases.csv',
    'Kea IPv4': 'kea4.csv', 'Kea IPv6': 'kea6.csv', 'Unbound host': 'unbound.csv',
    'Gateway': 'gateways.csv', 'Static route': 'routes.csv', 'Firewall rule': 'firewall.csv',
    'Port forward': 'forwards.csv', 'Wake-on-LAN': 'wol.csv',
}
# Resolve entry points on every build so the comparison follows edits in the HTML.
ENTRY = {
    'gres': "for(const kind of ['gre','gif'])", 'gifs': "for(const kind of ['gre','gif'])",
    'ppps': "record('interfaces > wan','PPPoE WAN'",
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
    'Port forward': "layout('nat','rule'", 'Wake-on-LAN': "layout('wol','wolentry'",
    'Firewall rule': "layout('filter','rule'", 'CSV': 'const columns=names.map'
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


def markdown(rows):
    """Keep reference order and comparison IDs consistent across all three exports."""
    counts = Counter(row[3] for row in rows)
    with (ROOT/'conversion-coverage.csv').open(encoding='utf8', newline='') as stream:
        reference = list(csv.reader(stream))[1:]
    lines = [
        '# Portshift conversion checklist', '',
        f'This table matches all **{len(rows)} entries** in [conversion-coverage.csv](../conversion-coverage.csv) '
        'to the browser converter. The numbers match the [CSV](Portshift-comparison.csv) and '
        '[Excel workbook](Portshift-comparison.xlsx). Row 1 is the first data row after the header.', '',
        '| Status | Entries | What this means |', '|---|---:|---|',
        f"| Mapped | {counts['Mapped']} | A tested CSV field in one of {len(EXAMPLES)} layouts. The same header may occur in several layouts. |",
        f"| Unmapped | {counts['Unmapped']} | One catch-all entry for unrecognized CSV columns. |",
        f"| Partial | {counts['Partial']} | XML sections with some implemented settings. Review the remaining items below. |",
        f"| Separate export | {counts['Separate export']} | Vouchers and graph history have separate outputs outside the restore. |",
        '', '## How to read the results', '',
        'The reference combines individual CSV fields and whole XML sections. These counts cannot measure '
        'the percentage of a router that will migrate. For a specific backup, select **Review conversion** '
        'in the [app](../index.html) and **Download field comparison CSV**. Inspect every row with a nonzero '
        'review count and the list of skipped records. A mapped value can still require manual activation.',
        '', 'The [browser tests](../csv_checks.py) read the synthetic examples below, check the XML '
        'destinations and try each listed alternative header. For example, `ip`, `ipaddr` and `ipaddress` '
        'are alternatives for a single field. Supply just one spelling in a file. Blank optional values '
        'and unsupported input combinations can behave differently from the examples.',
        '', 'Use **one layout per file**. All layouts except Dnsmasq require the destination XML. '
        'For a full migration, use both routers’ XML backups. See the [migration guide](../README.md) '
        'and [OPNsense 26.7 lab results](../LAB-VALIDATION.md).',
    ]
    notes = {
        'Port forward': 'Requires a NAT section. Rules stay disabled with no automatic pass. Verify source scope and port ranges.',
        'Wake-on-LAN': 'Install and initialize os-wol first. Include interface and MAC with no IP or hostname column.',
        'Firewall rule': 'Use explicit endpoints and protocol. Rules start disabled. A populated unknown column skips the row.',
        'DHCP reservation': 'Use the default Dnsmasq destination. Without a target backup the app produces a Hosts CSV.',
        'Firewall alias': 'The sample URL is a placeholder. Replace it with a verified HTTPS feed before use. URL aliases start disabled.',
        'Kea IPv4': 'Select Kea for DHCPv4. The example needs an existing subnet for 192.168.1.0/24 on lan.',
        'Kea IPv6': 'Use a full IPv6 address. The example needs an existing 2001:db8:5::/64 subnet on lan. An out-of-subnet prefix is skipped separately.',
        'Unbound host': 'Hosts start disabled unless publication is selected and Unbound is enabled. Quote comma-separated address lists.',
        'Gateway': 'The new gateway starts disabled. Check the next hop before activating it.',
        'Static route': 'Use a target containing the named gateway. The example references OFFICE from the gateway example. Routes start disabled.',
    }
    previous = None
    for row, source in zip(rows, reference, strict=True):
        num, kind, name, status, done, todo, key, refs = row
        links = ', '.join(f'[L{n}](../index.html#L{n})' for n in refs.split(', '))
        if kind != previous:
            if kind in EXAMPLES:
                lines += ['', f'## {kind}', '', notes[kind], '',
                          f'[Example CSV](../examples/{EXAMPLES[kind]}) · Converter {links}', '',
                          '| # | Accepted headers | Requirement | Status | CSV output | XML destination or action | Behavior |',
                          '|---:|---|---|---|---|---|---|']
            elif kind == 'CSV':
                lines += ['', '## Other CSV columns', '']
            else:
                lines += ['', '## XML section comparison', '',
                          'The first 26 rows here cover the pfSense backup menu. The remaining rows cover additional XML sections. '
                          'The XML keys identify the source sections. Code links point to an implementation entry point. '
                          'WireGuard is in the Package Manager row.', '',
                          '| # | Section and XML key | Status | Implemented | Remaining work or limits | Code |',
                          '|---:|---|---|---|---|---|']
            previous = kind
        if kind in EXAMPLES:
            headers = ' or '.join(f'`{h}`' for h in name.split(' / '))
            destination = 'Skip the row' if name=='disabled' and kind!='Unbound host' else f'`{key}`'
            lines.append(f'| {num} | {headers} | {source[2]} | {status} | {source[3]} | {destination} | {done} |')
        elif kind=='CSV':
            lines.append(f'**{num}. {name} — {status}.** {todo} Converter {links}.')
        else:
            label = f'{name} (`{key}`)' if name!=key else f'`{key}`'
            lines.append(f'| {num} | {label} | {status} | {done} | {todo} | {links} |')
    return '\n'.join(lines)+'\n'


def export(folder):
    from openpyxl import Workbook, load_workbook
    from openpyxl.styles import Alignment, Font, PatternFill
    from openpyxl.utils import get_column_letter
    folder.mkdir(parents=True,exist_ok=True)
    rows = comparison()
    (folder/'COMPARISON.md').write_text(markdown(rows),encoding='utf8')
    with (folder/'Portshift-comparison.csv').open('w',encoding='utf-8-sig',newline='') as stream:
        csv.writer(stream,lineterminator='\n').writerows([COLUMNS,*rows])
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
        f"{counts['Mapped']} supported CSV fields across {len(EXAMPLES)} layouts    •    {counts['Partial']} partial XML sections    •    {counts['Separate export']} separate exports",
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
    actual = list(verify.active.iter_rows(min_row=4,values_only=True))
    expected = [tuple(value if value!='' else None for value in row) for row in [COLUMNS,*rows]]
    assert actual==expected, 'Workbook data differs from the comparison'
    verify.close()
    print(dict(counts))


if __name__=='__main__':
    export(Path(sys.argv[1] if len(sys.argv)>1 else 'exports'))
