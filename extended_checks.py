"""Synthetic regression fixtures for the standalone converter."""
from xml.etree import ElementTree as ET

BASE = """<opnsense><system><hostname>lab</hostname></system><interfaces>
<lan><if>em1</if><ipaddr>192.168.1.1</ipaddr><subnet>24</subnet></lan><wan><if>em0</if><ipaddr>dhcp</ipaddr></wan>
</interfaces><nat/><OPNsense><Firewall><Filter version="1.0.5"/><Alias version="1.0.1"/></Firewall>
<Kea><dhcp4 version="1.0.8"/><dhcp6 version="1.0.3"/></Kea>
<unboundplus version="1.0.15"/><radvd version="1.0.1"/><DHCRelay version="1.0.1"/>
</OPNsense></opnsense>"""

NAT = """<pfsense><nat>
  <rule><interface>wan</interface><ipprotocol>inet</ipprotocol><protocol>tcp</protocol>
    <source><address>192.0.2.6</address></source><destination><network>wanip</network><port>8000-8002</port></destination>
    <target>192.168.1.10</target><local-port>9000</local-port><associated-rule-id>link01</associated-rule-id></rule>
  <outbound><rule><interface>wan</interface><protocol>udp</protocol><source><network>lan</network></source>
    <destination><any/></destination><sourceport>4000-4020</sourceport><dstport>123</dstport><natport>5123</natport></rule>
    <rule><interface>wan</interface><ipprotocol>inet6</ipprotocol><source><address>fd23:1::/64</address></source>
    <destination><any/></destination><target>2001:db8:12::4</target></rule></outbound>
  <npt><interface>wan</interface><source><address>fd23:45::/64</address></source>
    <destination><address>2001:db8:45::/64</address></destination></npt>
  <onetoone><interface>wan</interface><external>192.0.2.128</external>
    <source><address>192.168.1.128/28</address></source><destination><any/></destination></onetoone>
</nat><filter><rule><interface>wan</interface><type>pass</type><ipprotocol>inet</ipprotocol><protocol>tcp</protocol>
  <source><address>192.0.2.6</address></source><destination><address>192.168.1.10</address><port>9000-9002</port></destination>
  <associated-rule-id>link01</associated-rule-id></rule></filter></pfsense>"""


def check_nat(migrate):
    result = migrate(NAT, BASE)
    assert not result['skipped'], result['skipped']
    tree = ET.fromstring(result['output'])
    assert tree.findtext('nat/rule/pass') == 'rule'
    assert tree.findtext('nat/rule/disabled') == '1'
    assert tree.find('.//Filter/rules/rule') is None
    assert tree.findtext('.//snatrules/rule/target_port') == '5123'
    assert tree.findtext('.//snatrules/rule[2]/ipprotocol') == 'inet6'
    assert tree.findtext('.//npt/rule/destination_net') == '2001:db8:45::/64'
    assert tree.findtext('.//onetoone/rule/external') == '192.0.2.128/28'
    for change in ['<max>40</max>', '<disabled/>', '<log/>', '<tag>lab</tag>']:
        test = migrate(NAT.replace('<type>pass',change+'<type>pass'),BASE)
        limited = ET.fromstring(test['output'])
        assert limited.find('nat/rule/pass') is None
        assert limited.find('.//Filter/rules/rule') is not None
    for change in [('9000-9002','9000-9001'), ('<type>pass','<type>block')]:
        test = migrate(NAT.replace(*change),BASE)
        assert ET.fromstring(test['output']).find('nat/rule/pass') is None
    for change in [('45::/64</address></destination>','45::/56</address></destination>'),
                   ('<local-port>9000','<local-port>65535'), ('4000-4020','4020-4000')]:
        assert migrate(NAT.replace(*change),BASE)['skipped']
    return result['output']


IPV6 = """<pfsense><interfaces><lan><if>igb1</if><ipaddr>192.168.1.1</ipaddr><subnet>24</subnet>
  <ipaddrv6>2001:db8:5::1</ipaddrv6><subnetv6>64</subnetv6></lan></interfaces>
<dhcpdv6><lan><enable/><domainsearchlist>corp.test; lab.test</domainsearchlist><range><from>::110</from><to>::220</to></range>
  <pdprefix>2001:db8:400::</pdprefix><pdprefixlen>48</pdprefixlen><pddellen>64</pddellen>
  <staticmap><duid>00:03:00:01:02:22:33:44:55:66</duid><ipaddrv6>::a</ipaddrv6><hostname>lab</hostname>
    <pdprefix>2001:db8:5:0:222::/80</pdprefix></staticmap>
  <ramode>stateless_dhcp</ramode><rapriority>high</rapriority><radvd-dns>enabled</radvd-dns>
  <ravalidlifetime>86400</ravalidlifetime><rapreferredlifetime>1800</rapreferredlifetime>
  <raminrtradvinterval>90</raminrtradvinterval><ramaxrtradvinterval>300</ramaxrtradvinterval>
  <raadvdefaultlifetime>900</raadvdefaultlifetime><radomainsearchlist>lab.test;v6.lab.test</radomainsearchlist>
  <radnsserver>2001:db8:5::1</radnsserver><radnsserver>2001:db8:5::a</radnsserver>
</lan></dhcpdv6>
<dhcrelay><interface>wan</interface><server>192.0.2.4</server></dhcrelay>
<dhcrelay6><interface>wan</interface><server>2001:db8:110::2,2001:db8:110::3</server><agentoption/></dhcrelay6>
<unbound><acls><aclname>LabClients</aclname><aclaction>allow</aclaction><description>Test group</description>
  <row><acl_network>2001:db8:5::</acl_network><mask>64</mask></row>
  <row><acl_network>192.168.1.0</acl_network><mask>24</mask></row></acls></unbound></pfsense>"""


def check_v6(migrate):
    options = dict(network=True, newKea=True)
    result = migrate(IPV6, BASE, **options)
    assert not result['skipped'], result['skipped']
    tree = ET.fromstring(result['output'])
    assert tree.findtext('.//subnet6/option_data/domain_search')=='corp.test,lab.test'
    for invalid in ['bad_name','192.0.2.1']:
        assert migrate(IPV6.replace('corp.test',invalid), BASE, **options)['skipped']
    assert tree.findtext('.//subnet6/pools') == '2001:db8:5::110-2001:db8:5::220'
    assert tree.findtext('.//pd_pool/subnet') == tree.find('.//subnet6').get('uuid')
    assert tree.findtext('.//pd_pool/delegated_len') == '64'
    restricted = migrate(IPV6.replace('<enable/>','<enable/><denyunknown/>'), BASE, **options)
    restricted_tree = ET.fromstring(restricted['output'])
    assert restricted['skipped'] and restricted_tree.find('.//pd_pool') is None
    assert restricted_tree.find('.//subnet6/pools') is None
    assert tree.findtext('.//reservation/prefix') == '2001:db8:5:0:222::/80'
    assert tree.findtext('.//reservation/ip_address') == '2001:db8:5::a'
    assert tree.findtext('.//radvd/entries/mode') == 'stateless'
    assert tree.findtext('.//radvd/entries/enabled') == '0'
    assert tree.findtext('.//radvd/entries/DNSSL') == 'lab.test,v6.lab.test'
    assert tree.findtext('.//radvd/entries/RDNSS') == '2001:db8:5::1,2001:db8:5::a'
    assert tree.findtext('.//acl/networks') == '2001:db8:5::/64,192.168.1.0/24'
    assert tree.findtext('.//acl/enabled') == '0'
    assert len(tree.findall('.//relays')) == 2
    assert tree.findtext('.//relays[2]/destination') == tree.find('.//destinations[2]').get('uuid')
    assert tree.findtext('.//relays[2]/enabled') == '0'
    for change in [('>90<','>290<'),('>900<','>200<'),('>48<','>65<'),('400::','5::'),
                   ('110::2','badIP'),('>allow<','>unknown<'),('192.168.1.0','192.168.1.3')]:
        assert migrate(IPV6.replace(*change), BASE, **options)['skipped'], change
    outside = migrate(IPV6.replace('5:0:222::/80','222::/64'),BASE,**options)
    assert outside['skipped'] and ET.fromstring(outside['output']).find('.//reservation/prefix') is None
    assert ET.fromstring(outside['output']).findtext('.//reservation/ip_address')=='2001:db8:5::a'
    old = IPV6.replace('<pdprefix>2001:db8:400::</pdprefix>',
        '<prefixrange><from>2001:db8:900::</from><to>2001:db8:900:f::</to><prefixlength>64</prefixlength></prefixrange>')
    assert ET.fromstring(migrate(old, BASE, **options)['output']).findtext('.//pd_pool/prefix_len') == '60'
    assert migrate(old.replace('900:f::','900:e::'), BASE, **options)['skipped']
    return result['output']

TABLES = [
    ("interface,mac,ipaddr,hostname,descr,disabled\nlan,02:00:00:00:02:01,192.168.1.23,front,Desk,no", dict(kea4=True)),
    ("interface;duid;ipaddrv6;hostname;pdprefix;descr\nlan;00:03:00:01:02:11:33:44:55:66;2001:db8:5::23;back;2001:db8:5:0:333::/80;Lab", {}),
    ('host,domain,ip,description\napp,lab.test,"192.168.1.23,2001:db8:5::23",Test', {}),
    ("name,interface,gateway,monitor,weight,description\nOFFICE,lan,192.168.1.5,192.168.1.6,2,East", {}),
    ("network\tgateway\tdescr\n10.30.0.0/16\tOFFICE\tBranch", {}),
]


def check_tables(migrate):
    base = BASE.replace('<nat/>','<nat/><staticroutes version="1.0.1"/>').replace(
        '<OPNsense>', '<OPNsense><Gateways version="1.0.0"/>')
    setup = IPV6.replace('<dhcpdv6>', '<dhcpd><lan><enable/></lan></dhcpd><dhcpdv6>')
    target = migrate(setup,base,network=True,newKea=True,kea4=True)['output']
    for csv_text,options in TABLES:
        result = migrate(csv_text,target,**options)
        assert len(result['added'])==(2 if 'pdprefix' in csv_text else 1) and not result['skipped'],result['skipped']
        target = result['output']
        assert migrate(csv_text,target,**options)['skipped']
    tree = ET.fromstring(target)
    assert tree.findtext(".//dhcp4/reservations/reservation/hw_address")=='02:00:00:00:02:01'
    assert tree.findtext(".//dhcp6/reservations/reservation[hostname='back']/prefix")=='2001:db8:5:0:333::/80'
    assert [r.findtext('rr') for r in tree.findall('.//unboundplus/hosts/host')]==['A','AAAA']
    assert tree.findtext('.//unboundplus/hosts/host/enabled')=='0'
    assert tree.findtext('.//gateway_item/disabled')=='1'
    assert tree.findtext('.//gateway_item/weight')=='2'
    assert tree.findtext('.//staticroutes/route/gateway')=='OFFICE'
    assert tree.findtext('.//staticroutes/route/enabled')=='0'
    bad4 = TABLES[0][0].replace('1.23','1.33')
    for txt in [bad4.replace(',no',',yes'),bad4.replace('lan,','invalid,'),bad4.replace('1.33','2.33')]:
        check = migrate(txt,target,kea4=True)
        assert not check['added'] and check['skipped']
    bad6 = TABLES[1][0].replace('lan;','wan;')
    assert not migrate(bad6,target)['added']
    assert not migrate(TABLES[-1][0],base)['added']
    partial = migrate("host,domain,ip,owner\nnew,lab.test,192.168.1.9,SECRET\nwrong,lab.test,invalid,SECRET",target)
    assert partial['audit'][0]['mapped']==1 and partial['audit'][3]['review']==2
    assert 'SECRET' not in str(partial)
    disabled_alias='name,type,address,disabled\nOffice,host,192.0.2.50,yes'
    assert not migrate(disabled_alias,target)['added']
    assert not migrate('mac,ipaddr,disabled\n02:00:00:00:00:02,192.168.1.4,1',None)['added']
    blank_prefix='interface,duid,ipaddrv6,pdprefix\nlan,00:01:02:03,2001:db8:5::100,'
    accepted=migrate(blank_prefix,target)
    assert not accepted['skipped'] and not accepted['manual']
    return target

LIMITS = """<pfsense><syslog><ipproto>ipv6</ipproto><format>rfc5424</format>
<remoteserver>[2001:db8::6]:1514</remoteserver><remoteserver2>log.lab.test</remoteserver2>
<remoteserver3>192.0.2.10:514</remoteserver3></syslog>
<dnshaper><queue><name>Download</name><number>12</number><bandwidth><item><bw>25</bw><bwscale>Mb</bwscale></item></bandwidth>
<mask>dstaddress</mask><maskbits>32</maskbits><qlimit>80</qlimit><delay>20</delay><buckets>256</buckets>
<sched>fq_codel</sched><param_fq_codel_quantum>1514</param_fq_codel_quantum>
<param_fq_codel_limit>5120</param_fq_codel_limit><param_fq_codel_flows>512</param_fq_codel_flows>
<param_fq_codel_target>5</param_fq_codel_target><param_fq_codel_interval>100</param_fq_codel_interval>
<queue><name>LabClients</name><weight>20</weight><mask>srcaddress</mask><maskbitsv6>128</maskbitsv6>
<aqm>codel</aqm><param_codel_target>8</param_codel_target><param_codel_interval>120</param_codel_interval><ecn>yes</ecn>
</queue></queue></dnshaper></pfsense>"""


def check_limits(migrate):
    base = BASE.replace('</OPNsense>','<Syslog version="1.0.2"/><TrafficShaper version="1.0.3"/></OPNsense>')
    result = migrate(LIMITS,base)
    assert not result['skipped'],result['skipped']
    tree = ET.fromstring(result['output'])
    assert tree.findtext('.//destination/transport')=='udp6'
    assert tree.findtext('.//destination/port')=='1514'
    assert tree.findtext('.//destination[2]/rfc5424')=='1'
    assert tree.findtext('.//destination[3]/transport')=='udp4'
    assert tree.findtext('.//pipes/pipe/scheduler')=='fq_codel'
    assert tree.findtext('.//pipes/pipe/fqcodel_quantum')=='1514'
    assert tree.findtext('.//pipes/pipe/queue')=='80'
    assert tree.findtext('.//pipes/pipe/mask')=='dst-ip'
    assert tree.findtext('.//queues/queue/mask')=='src-ip6'
    assert tree.findtext('.//queues/queue/codel_ecn_enable')=='1'
    assert tree.findtext('.//queues/queue/codel_interval')=='120'
    for before,after in [(':1514',':99999'),('>80<','>120<'),('>1514<','>-1<'),('>256<','>65536<')]:
        assert migrate(LIMITS.replace(before,after),base)['skipped']
    return result['output']

DYNAMIC = """<pfsense><interfaces>
<lan><if>igb1</if><ipaddr>192.168.1.1</ipaddr><subnet>24</subnet><ipaddrv6>track6</ipaddrv6>
<track6-interface>wan</track6-interface><track6-prefix-id>12</track6-prefix-id></lan>
<wan><if>igb0</if><ipaddr>dhcp</ipaddr><ipaddrv6>dhcp6</ipaddrv6>
<dhcp6-ia-pd-len>8</dhcp6-ia-pd-len><dhcp6-ia-pd-send-hint/><dhcp6prefixonly/></wan>
</interfaces></pfsense>"""


def check_dynamic(migrate):
    options = dict(network=True,dynamic6=True)
    result = migrate(DYNAMIC,BASE,**options)
    assert not result['skipped'],result['skipped']
    tree = ET.fromstring(result['output'])
    assert tree.findtext('interfaces/wan/dhcp6-ia-pd-len')=='8'
    assert tree.findtext('interfaces/wan/dhcp6prefixonly')=='1'
    assert tree.findtext('interfaces/wan/dhcp6-ia-pd-send-hint')=='1'
    assert tree.findtext('interfaces/lan/ipaddrv6')=='idassoc6'
    assert tree.findtext('interfaces/lan/track6-prefix-id')=='12'
    assert any('/56' in row for row in result['added'])
    assert migrate(DYNAMIC,BASE,network=True)['skipped']
    for before,after in [('>8<','>3<'),('>12<','>256<'),('>wan<','>opt1<'),('>8<','>56<')]:
        invalid=migrate(DYNAMIC.replace(before,after),BASE,**options)
        assert invalid['skipped'] and ET.fromstring(invalid['output']).find('interfaces/wan/ipaddrv6') is None
    other=BASE.replace('</interfaces>','<opt1><if>em2</if><ipaddrv6>idassoc6</ipaddrv6><track6-interface>wan</track6-interface><track6-prefix-id>12</track6-prefix-id></opt1></interfaces>')
    assert migrate(DYNAMIC,other,**options)['skipped']
    return result['output']


def run_extended(migrate):
    return [check_nat(migrate), check_v6(migrate), check_tables(migrate), check_limits(migrate), check_dynamic(migrate)]
