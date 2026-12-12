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


def run_extended(migrate):
    return [check_nat(migrate), check_v6(migrate)]

IPV6 = """<pfsense><interfaces><lan><if>igb1</if><ipaddr>192.168.1.1</ipaddr><subnet>24</subnet>
  <ipaddrv6>2001:db8:5::1</ipaddrv6><subnetv6>64</subnetv6></lan></interfaces>
<dhcpdv6><lan><enable/><range><from>::110</from><to>::220</to></range>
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
    assert tree.findtext('.//subnet6/pools') == '2001:db8:5::110-2001:db8:5::220'
    assert tree.findtext('.//pd_pool/subnet') == tree.find('.//subnet6').get('uuid')
    assert tree.findtext('.//pd_pool/delegated_len') == '64'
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
