"""Check the published input examples against each documented destination in Chromium."""
import csv
import io
from itertools import groupby
from xml.etree import ElementTree as ET

from coverage_export import ROOT, EXAMPLES
from extended_checks import BASE


def check_reference(migrate):
    target = BASE.replace('<nat/>', '<nat/><wol version="1.0.0"/><dnsmasq version="1.0.9"/><staticroutes version="1.0.1"/>').replace(
        '<OPNsense>', '<OPNsense><Gateways version="1.0.0"/>').replace(
        '<unboundplus version="1.0.15"/>',
        '<unboundplus version="1.0.15"><general><enabled>1</enabled></general></unboundplus>')
    for family, subnet in [(4, '192.168.1.0/24'), (6, '2001:db8:5::/64')]:
        version = '1.0.8' if family == 4 else '1.0.3'
        target = target.replace(f'<dhcp{family} version="{version}"/>',
            f'<dhcp{family} version="{version}"><subnets><subnet{family} uuid="subnet-{family}">'
            f'<subnet_id>1</subnet_id><interface>lan</interface><subnet>{subnet}</subnet>'
            f'</subnet{family}></subnets></dhcp{family}>')
    with (ROOT/'conversion-coverage.csv').open(newline='',encoding='utf8') as stream:
        rows = [row for row in csv.reader(stream) if row[5]=='Mapped in browser tests']
    checks = 0
    for name, group in groupby(rows, key=lambda row: row[0]):
        fields = list(group)
        source = (ROOT/'examples'/EXAMPLES[name]).read_text(encoding='utf8')
        headers, values = list(csv.reader(io.StringIO(source)))
        alternatives = [row[1].split(' / ') for row in fields]
        assert headers == [a[0] for a in alternatives], name
        opts = dict(kea4=name=='Kea IPv4',publishHosts=True)
        result = migrate(source,target,**opts)
        assert not result['skipped'] and not result['manual'], (name,result['skipped'],result['manual'])
        root = ET.fromstring(result['output'])
        for col, (_,key,_,_,path,_,_) in enumerate(fields):
            expected = values[col]
            if key=='disabled':
                changed = source.replace(',no\n', ',yes\n')
                off = migrate(changed,target,**opts)
                if name=='Unbound host':
                    assert root.findtext(path)=='1'
                    assert ET.fromstring(off['output']).findtext(path)=='0'
                else:
                    assert not off['added'] and off['skipped'], name
            else:
                if key=='interface / iface' and name.startswith('Kea'):
                    expected = 'subnet-'+name[-1]
                assert root.findtext(path)==expected, (name,key,path)
            checks += 1
            for alt in alternatives[col][1:]:
                variant = headers.copy()
                variant[col] = alt
                renamed = ','.join(variant)+'\n'+source.split('\n',1)[1]
                repeat = migrate(renamed,target,**opts)
                assert not repeat['skipped'] and not repeat['manual'], (name,alt)
                assert ET.fromstring(repeat['output']).findtext(path)==expected, (name,alt)
                checks += 1
        if name=='Port forward':
            assert root.findtext('nat/rule/disabled')=='1' and root.find('nat/rule/pass') is None
            for old,new in [('8443','65536'),(',443,',',,'),('tcp','gre'),('wanip','unknown'),('inet,','inet6,')]:
                bad=migrate(source.replace(old,new),target,**opts)
                assert bad['skipped'] and not bad['added'],old
            assert not migrate(source,result['output'],**opts)['added']
        if name=='Wake-on-LAN':
            assert not migrate(source.replace('02:','01:'),target,**opts)['added']
            assert not migrate(source,result['output'],**opts)['added']
            assert not migrate(source,BASE,**opts)['added']
        if name=='Firewall rule':
            assert root.findtext('.//rules/rule/enabled')=='0'
            for token,replacement in [('TCP,',','),('192.0.2.21',''),('192.0.2.21','unknown_alias'),('8443','65536'),
                                      ('inet,','inet6,'),(',1,Lab',',oops,Lab')]:
                bad=migrate(source.replace(token,replacement),target,**opts)
                assert bad['skipped'] and not bad['added'],token
            extra=source.replace('descr\n','descr,schedule\n').replace('restriction\n','restriction,weekday\n')
            assert not migrate(extra,target,**opts)['added']
            minimal='action,interface,protocol,source,destination\npass,lan,udp,lan,any\n'
            rule=ET.fromstring(migrate(minimal,target,**opts)['output']).find('.//rules/rule')
            assert rule.findtext('log')=='0' and rule.findtext('enabled')=='0'
        if name=='DHCP reservation':
            hosts = migrate(source,None)['output']
            record, = csv.DictReader(io.StringIO(hosts))
            assert record=={f[3]:v for f,v in zip(fields,values) if f[1]!='disabled'}
        if name in ('Gateway','Static route','Firewall alias'):
            assert root.findtext({'Gateway':'.//gateway_item/disabled','Static route':'.//route/enabled',
                                  'Firewall alias':'.//alias/enabled'}[name])==('1' if name=='Gateway' else '0')
        target = result['output']
    print(f'Checked {len(rows)} CSV field mappings and {checks-len(rows)} alternative headers')
    return target
