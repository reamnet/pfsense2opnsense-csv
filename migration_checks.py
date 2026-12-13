"""Conversion tests for optional service and high availability migrations."""
from xml.etree import ElementTree as ET
from extended_checks import BASE

HA = """<pfsense><interfaces>
<lan><enable/><if>igb1</if><ipaddr>10.71.0.1</ipaddr><subnet>24</subnet></lan>
<opt1><enable/><if>igb2</if><ipaddr>10.72.0.1</ipaddr><subnet>30</subnet></opt1></interfaces>
<hasync><pfsyncenabled>on</pfsyncenabled><pfsyncinterface>opt1</pfsyncinterface><pfsyncpeerip>10.72.0.2</pfsyncpeerip>
<synchronizetoip>10.72.0.2</synchronizetoip><password>CONFIG-SECRET</password></hasync>
<virtualip><vip><mode>carp</mode><interface>lan</interface><vhid>41</vhid><advbase>1</advbase>
<advskew>0</advskew><subnet>10.71.0.10</subnet><subnet_bits>24</subnet_bits><password>LabCarpKey</password>
<descr>Shared lab address</descr></vip></virtualip>
<filter><rule><type>pass</type><interface>opt1</interface><protocol>pfsync</protocol><ipprotocol>inet</ipprotocol>
<source><address>10.72.0.2</address></source><destination><address>10.72.0.1</address></destination>
<descr>HA peer only</descr></rule></filter></pfsense>"""

HA_BASE=BASE.replace('</interfaces>','''<opt1><if>em2</if><enable>1</enable></opt1></interfaces>
<hasync version="1.0.2"><pfsyncversion>1400</pfsyncversion></hasync><virtualip version="1.0.0"/>''')


def check_ha(migrate):
    options=dict(network=True,ha=True,stateSync=True)
    result=migrate(HA,HA_BASE,**options)
    assert not result['skipped'],result['skipped']
    assert 'CONFIG-SECRET' not in str(result)
    root=ET.fromstring(result['output'])
    assert root.findtext('hasync/pfsyncinterface')=='opt1'
    assert root.findtext('hasync/pfsyncpeerip')=='10.72.0.2'
    assert root.findtext('hasync/pfsyncversion')=='1400'
    assert root.find('hasync/synchronizetoip') is None
    assert root.findtext('virtualip/vip/vhid')=='41'
    assert root.findtext('.//rules/rule/enabled')=='0'
    assert root.findtext('.//rules/rule/protocol')=='PFSYNC'
    for params in [dict(network=True,ha=True),dict(stateSync=True)]:
        assert ET.fromstring(migrate(HA,HA_BASE,**params)['output']).find('hasync/pfsyncinterface') is None
    for bad in ['10.72.0.1','10.72.0.3','10.72.0.0','10.72.1.2','192.0.2.1','']:
        tree=ET.fromstring(migrate(HA.replace('10.72.0.2',bad),HA_BASE,**options)['output'])
        assert tree.find('hasync/pfsyncinterface') is None
    for before,after in [('>on<','>off<'),('>opt1<','>wan<'),('>opt1<','>lan<')]:
        assert ET.fromstring(migrate(HA.replace(before,after),HA_BASE,**options)['output']).find('hasync/pfsyncinterface') is None
    occupied=HA_BASE.replace('</hasync>','<pfsyncpeerip>10.0.0.5</pfsyncpeerip></hasync>')
    assert ET.fromstring(migrate(HA,occupied,**options)['output']).findtext('hasync/pfsyncpeerip')=='10.0.0.5'
    return ET.tostring(root,encoding='unicode')


PLUGINS="""<pfsense><installedpackages>
<lldpd><config><interfaces>lan</interfaces><lldp_proto>passive</lldp_proto><cdp_proto>passive</cdp_proto>
<fdp_proto>disabled</fdp_proto><edp_proto>passive</edp_proto><ndp_proto>passive</ndp_proto></config></lldpd>
<zabbixagentlts><config><hostname>Lab Router</hostname><server>10.71.0.5,monitor.test</server>
<serveractive>monitor.test:10051</serveractive><listenip>192.168.1.1</listenip><listenport>10056</listenport>
<timeout>6</timeout><startagents>4</startagents><buffersize>180</buffersize><refreshactchecks>90</refreshactchecks>
<userparams>DO-NOT-COPY</userparams></config></zabbixagentlts>
<netsnmp><config><row><ipaddress>192.168.1.1</ipaddress><snmpport>161</snmpport><transport>udp</transport></row></config></netsnmp>
<netsnmphostinfo><config><syscontact>admin@example.org</syscontact><syslocation>Main lab</syslocation></config></netsnmphostinfo>
</installedpackages></pfsense>"""

PLUGIN_BASE=BASE.replace('</OPNsense>','''<lldpd><general version="1.0.1"><enabled>0</enabled></general></lldpd>
<ZabbixAgent version="1.2.4"><local><hostname>Zabbix agent</hostname></local>
<settings><main><enabled>0</enabled><serverList>127.0.0.1</serverList></main><features/><tuning/></settings></ZabbixAgent>
<netsnmp><general version="1.0.0"><enabled>0</enabled></general></netsnmp></OPNsense>''')


def check_plugins(migrate):
    assert not migrate(PLUGINS,PLUGIN_BASE)['added']
    assert len(migrate(PLUGINS,BASE,pluginSettings=True)['skipped'])==4
    result=migrate(PLUGINS,PLUGIN_BASE,pluginSettings=True)
    assert not result['skipped'],result['skipped']
    assert 'DO-NOT-COPY' not in str(result)
    tree=ET.fromstring(result['output'])
    assert tree.findtext('.//lldpd/general/interface')=='em1'
    assert tree.findtext('.//lldpd/general/sonmp')=='1'
    assert tree.findtext('.//lldpd/general/cdp')=='1'
    assert tree.findtext('.//lldpd/general/fdp')=='0'
    assert tree.findtext('.//netsnmp/general/syslocation')=='Main lab'
    assert tree.findtext('.//netsnmp/general/listen')=='192.168.1.1'
    assert tree.findtext('.//ZabbixAgent/local/hostname')=='Lab Router'
    assert tree.findtext('.//ZabbixAgent/settings/main/listenPort')=='10056'
    assert tree.findtext('.//ZabbixAgent/settings/features/activeCheckServers')=='monitor.test:10051'
    assert tree.findtext('.//ZabbixAgent/settings/tuning/bufferSize')=='180'
    assert all(n.text=='0' for n in tree.findall('.//enabled'))
    for before,after in [('>lan<','>opt7<'),('>passive<','>active<'),('>6</timeout>','>31</timeout>'),
                         ('>161<','>1161<'),('>udp<','>tcp<'),('192.168.1.1','10.3.0.2'),
                         ('<userparams>','<tlsconnect>psk</tlsconnect><userparams>')]:
        assert migrate(PLUGINS.replace(before,after),PLUGIN_BASE,pluginSettings=True)['skipped'],before
    prior=PLUGIN_BASE.replace('127.0.0.1','192.0.2.9')
    assert 'Lab Router' not in migrate(PLUGINS,prior,pluginSettings=True)['output']
    return result['output']

ADMIN="""<pfsense><system><webgui><session_timeout>30</session_timeout></webgui>
<user><name>laboperator</name><uid>3200</uid><descr>Lab operator</descr><expires>02/29/2028</expires>
<authorizedkeys>PRIVATE-CHECK</authorizedkeys><priv>page-all</priv></user></system>
<syslog><remoteserver>10.3.0.4:5514</remoteserver><format>rfc5424</format><filter/><resolver/><dhcp/>
<portalauth/><vpn/><dpinger/><hostapd/><ntpd/><routing/><ppp/></syslog>
<sysctl><item><tunable>net.inet.tcp.keepidle</tunable><value>600000</value></item>
<item><tunable>net.inet.tcp.keepintvl</tunable><value>45000</value></item>
<item><tunable>net.inet.tcp.keepcnt</tunable><value>6</value></item>
<item><tunable>net.inet.tcp.msl</tunable><value>30000</value></item></sysctl></pfsense>"""
ADMIN_BASE=BASE.replace('</system>','<webgui/></system><sysctl version="1.0.0"/>').replace(
    '</OPNsense>','<Syslog version="1.0.0"/></OPNsense>')


def check_admin(migrate):
    opts=dict(guiTimeout=True,accounts=True,tuning=True)
    result=migrate(ADMIN,ADMIN_BASE,**opts)
    assert not result['skipped'],result['skipped']
    tree=ET.fromstring(result['output'])
    assert tree.findtext('system/webgui/session_timeout')=='30'
    assert tree.findtext('system/user/expires')=='02/29/2028'
    assert tree.findtext('system/user/disabled')=='1' and 'PRIVATE-CHECK' not in str(result)
    assert len(tree.findall('sysctl/item'))==4
    assert tree.findtext('.//destination/enabled')=='0'
    assert {'filterlog','unbound','kea-dhcp4','openvpn','ppp','captiveportal'}<=set(tree.findtext('.//destination/program').split(','))
    for before,after in [('30</session','300</session'),('2028','2027'),('>600000<','>60<'),('<filter/>','<auth/>')]:
        assert migrate(ADMIN.replace(before,after),ADMIN_BASE,**opts)['skipped']
    scoped=migrate(ADMIN.replace('<filter/>','<logall/>'),ADMIN_BASE,**opts)
    assert ET.fromstring(scoped['output']).find('.//destination/program') is None
    locked=ET.fromstring(migrate(ADMIN,ADMIN_BASE)['output'])
    assert locked.find('system/webgui/session_timeout') is None and locked.find('system/user') is None
    return result['output']

PORTAL="""<pfsense><captiveportal><guest><interface>lan</interface><timeout>300</timeout>
<auth_method>authserver</auth_method><auth_server>Local Database</auth_server>
<noconcurrentlogins>last</noconcurrentlogins><descr>Lab access</descr></guest></captiveportal></pfsense>"""


def check_portal(migrate):
    base=BASE.replace('</OPNsense>','<captiveportal version="1.0.6"/></OPNsense>')
    result=migrate(PORTAL,base)
    assert not result['skipped'],result['skipped']
    zone=ET.fromstring(result['output']).find('.//zones/zone')
    assert zone.findtext('authservers')=='Local Database'
    assert zone.findtext('concurrentlogins')=='0' and zone.findtext('enabled')=='0'
    assert zone.findtext('disableRules')=='1'
    for old,new in [('last','first'),('Local Database','External'),('<timeout>','<localauth_priv/><timeout>'),
                    ('<timeout>','<auth_server2>Other</auth_server2><timeout>')]:
        bad=migrate(PORTAL.replace(old,new),base)
        assert bad['skipped'] and ET.fromstring(bad['output']).find('.//zones/zone') is None
    assert migrate(PORTAL,result['output'])['skipped']
    return result['output']

from service_checks import PPP

TAGGED = PPP.replace('>igb0<','>igb0.101<').replace('</pfsense>', '''<vlans><vlan>
<if>igb0</if><tag>101</tag><pcp>3</pcp><proto>802.1q</proto><vlanif>igb0.101</vlanif>
<descr>Provider</descr></vlan></vlans></pfsense>''')


def check_tagged(migrate):
    base=BASE.replace('<wan><if>','<wan><enable>1</enable><if>').replace('<nat/>','<nat/><vlans version="1.0.0"/>')
    opts=dict(pppoe=True,network=True,taggedPpp=True)
    result=migrate(TAGGED,base,**opts)
    assert not result['skipped'],result['skipped']
    tree=ET.fromstring(result['output'])
    assert tree.findtext('interfaces/wan/if')=='pppoe0'
    assert tree.findtext('ppps/ppp/ports')==tree.findtext('vlans/vlan/vlanif')=='vlan01'
    assert tree.findtext('vlans/vlan/if')=='em0' and tree.findtext('vlans/vlan/tag')=='101'
    assert tree.findtext('vlans/vlan/pcp')=='3'
    for config in [dict(network=True,pppoe=True),dict(network=True,taggedPpp=True),dict(pppoe=True,taggedPpp=True)]:
        locked=ET.fromstring(migrate(TAGGED,base,**config)['output'])
        assert locked.find('vlans/vlan') is None and locked.findtext('interfaces/wan/if')=='em0'
    for before,after in [('>101<','>4095<'),('802.1q','802.1ad'),('>3<','>8<'),
                         ('1492','1500'),('>igb0<','>igb1<'),('>igb0.101<','>igb0.102<')]:
        bad=migrate(TAGGED.replace(before,after),base,**opts)
        root=ET.fromstring(bad['output'])
        assert bad['skipped'] and root.find('vlans/vlan') is None and root.find('ppps/ppp') is None
        assert root.findtext('interfaces/wan/if')=='em0'
    # Only the VLAN has an MVC model. Check the legacy PPP records above.
    tree.remove(tree.find('ppps'))
    return ET.tostring(tree,encoding='unicode')

GROUP_RULE = """<rule><type>pass</type><interface>{iface}</interface><ipprotocol>inet</ipprotocol>
<protocol>tcp</protocol><source><address>10.2.3.4</address></source>
<destination><address>192.168.1.12</address><port>443</port></destination><descr>Test {iface}</descr></rule>"""
GROUPS = ('<pfsense><ifgroups><ifgroupentry><ifname>WireGuard</ifname><members/></ifgroupentry></ifgroups><filter>'+
          ''.join(GROUP_RULE.format(iface=name) for name in ('WireGuard','openvpn','enc0'))+
          '<rule><type>block</type><interface>lan</interface><ipprotocol>inet6</ipprotocol><protocol>icmp</protocol>'
          '<icmptype>mtrace,mtraceresp</icmptype><source><any/></source><destination><any/></destination></rule>'
          '</filter></pfsense>')


def check_groups(migrate):
    base=BASE.replace('</OPNsense>','<wireguard><server version="1.0.1"/><general version="0.0.1"><enabled>1</enabled></general></wireguard>'
                      '<OpenVPN version="1.0.1"><Instances><Instance><enabled>1</enabled></Instance></Instances></OpenVPN>'
                      '<Swanctl version="1.0.0"><Connections><Connection><enabled>1</enabled></Connection></Connections></Swanctl></OPNsense>')
    result=migrate(GROUPS,base,vpnGroups=True)
    assert not result['skipped'],result['skipped']
    rules=ET.fromstring(result['output']).findall('.//Filter/rules/rule')
    assert [r.findtext('interface') for r in rules]==['wireguard','openvpn','enc0','lan']
    assert rules[-1].findtext('icmp6type')=='201,200'
    assert all(r.findtext('enabled')=='0' for r in rules)
    for locked in [migrate(GROUPS,base),migrate(GROUPS,BASE,vpnGroups=True),
                   migrate(GROUPS,base.replace('>1</enabled>', '>0</enabled>'),vpnGroups=True)]:
        assert len(ET.fromstring(locked['output']).findall('.//Filter/rules/rule'))==1
    custom=migrate(GROUPS.replace('<members/>','<members>lan</members>'),base,vpnGroups=True)
    assert len(ET.fromstring(custom['output']).findall('.//Filter/rules/rule'))==3
    return result['output']

SHAPE="""<pfsense><dnshaper><queue><name>voice</name>
<bandwidth><item><bw>20</bw><bwscale>Mb</bwscale></item></bandwidth>
<queue><name>phone</name><weight>75</weight></queue></queue></dnshaper>
<filter><rule><type>match</type><floating>yes</floating><interface>lan</interface><direction>in</direction>
<ipprotocol>inet</ipprotocol><protocol>udp</protocol><source><address>192.168.1.100</address></source>
<destination><any/><port>10000-11000</port></destination><dnpipe>phone</dnpipe><dscp>ef</dscp>
<descr>Voice media</descr></rule></filter></pfsense>"""


def check_shaper(migrate):
    base=BASE.replace('</OPNsense>','<TrafficShaper version="1.0.3"/></OPNsense>')
    result=migrate(SHAPE,base,matchShaper=True)
    assert not result['skipped'],result['skipped']
    tree=ET.fromstring(result['output'])
    assert tree.find('.//Filter/rules/rule') is None
    rule=tree.find('.//TrafficShaper/rules/rule')
    assert rule.findtext('target')==tree.find('.//queues/queue').get('uuid')
    assert rule.findtext('enabled')=='0' and rule.findtext('dscp')=='ef'
    assert rule.findtext('dst_port')=='10000-11000'
    assert migrate(SHAPE,base)['skipped']
    for old,new in [('>phone</dnpipe>','>missing</dnpipe>'),('>in<','>any<'),
                    ('<dscp>','<log/><dscp>'),('<dscp>','<pdnpipe>voice</pdnpipe><dscp>'),
                    ('<address>192.168.1.100</address>','<any/>')]:
        bad=migrate(SHAPE.replace(old,new),base,matchShaper=True)
        assert bad['skipped'] and ET.fromstring(bad['output']).find('.//rules/rule') is None
    return result['output']

def forward(source,target,ports='8443',protocol='tcp',host='wanip'):
    destination='<network>'+host+'</network>' if host=='wanip' else '<address>'+host+'</address>'
    if ports:
        destination+='<port>'+ports+'</port>'
    action='<nordr/>' if not target else '<target>'+target+'</target>'
    if target and ports:
        action+='<local-port>443</local-port>'
    origin='<address>'+source+'</address>' if source else '<any/>'
    return (f'<rule><interface>wan</interface><ipprotocol>inet</ipprotocol><protocol>{protocol}</protocol>'
            f'<source>{origin}</source><destination>{destination}</destination>{action}</rule>')


TRANSLATIONS=('<pfsense><nat>'+
    forward('192.0.2.1','')+forward('192.0.2.0/25','192.168.1.11')+
    forward('192.0.2.128/25','192.168.1.12')+forward('','192.168.1.13','8443','udp')+
    forward('192.0.2.5','192.168.1.15','','gre')+
    forward('192.0.2.5','192.168.1.16','','esp')+'</nat></pfsense>')


def check_translations(migrate):
    result=migrate(TRANSLATIONS,BASE)
    assert not result['skipped'],result['skipped']
    rules=ET.fromstring(result['output']).findall('nat/rule')
    assert len(rules)==6 and all(r.findtext('disabled')=='1' for r in rules)
    assert rules[0].findtext('nordr')=='1' and rules[0].find('target') is None
    assert [r.findtext('sequence') for r in rules]==['1','2','3','4','5','6']
    assert rules[-1].find('local-port') is None and rules[-2].find('local-port') is None
    for extra in [forward('192.0.2.5','192.168.1.77','8440-8450'),
                  forward('','192.168.1.2','8443','tcp/udp'),forward('192.0.2.4','192.168.1.3','444','esp'),
                  forward('','').replace('<nordr/>','<nordr/><target>192.168.1.21</target>')]:
        bad=migrate(TRANSLATIONS.replace('</nat>',extra+'</nat>'),BASE)
        assert bad['skipped'] and len(ET.fromstring(bad['output']).findall('nat/rule'))==6
    assert not migrate(TRANSLATIONS,result['output'])['added']
    return result['output']


def check_migrations(migrate):
    # Run every fixture in this module, including newly added checks.
    cases = [fn for name, fn in globals().items()
             if name.startswith('check_') and fn is not check_migrations and callable(fn)]
    documents = [check(migrate) for check in cases]
    print(f'Checked {len(documents)} migration scenarios with positive and negative cases')
    return documents

POOLS="""<pfsense><interfaces><lan><if>igb1</if><ipaddr>192.168.1.1</ipaddr><subnet>24</subnet>
<ipaddrv6>2001:db8:5::1</ipaddrv6><subnetv6>64</subnetv6></lan></interfaces>
<dhcpd><lan><enable/><ignoreclientuids/><range><from>192.168.1.100</from><to>192.168.1.150</to></range>
<staticmap><mac>02:00:00:00:00:11</mac><ipaddr>192.168.1.100</ipaddr></staticmap>
<staticmap><mac>02:00:00:00:00:12</mac><ipaddr>192.168.1.150</ipaddr></staticmap>
<staticmap><mac>02:00:00:00:00:13</mac><ipaddr>192.168.1.121</ipaddr></staticmap></lan></dhcpd>
<virtualip><vip><mode>ipalias</mode><interface>lan</interface><subnet>192.168.1.120</subnet>
<subnet_bits>32</subnet_bits><descr>Alias in pool</descr></vip></virtualip>
<dhcpdv6><lan><enable/><range><from>::110</from><to>::140</to></range>
<staticmap><duid>00:03:00:01:02:22:33:44:55:66</duid><ipaddrv6>::120</ipaddrv6></staticmap>
</lan></dhcpdv6></pfsense>"""


def check_pools(migrate):
    base=BASE.replace('<nat/>','<nat/><virtualip version="1.0.0"/>')
    opts=dict(kea4=True,network=True,newKea=True,splitKea=True)
    result=migrate(POOLS,base,**opts)
    assert not result['skipped'],result['skipped']
    root=ET.fromstring(result['output'])
    assert root.findtext('.//subnet4/match-client-id')=='0'
    assert root.findtext('.//subnet4/pools')=='192.168.1.101-192.168.1.119\n192.168.1.122-192.168.1.149'
    assert root.findtext('.//subnet6/pools')=='2001:db8:5::110-2001:db8:5::11f\n2001:db8:5::121-2001:db8:5::140'
    for policy in ['<denyunknown/>','<denyunknown>class</denyunknown>','<mac_allow>02:00</mac_allow>',
                   '<mac_deny>02:00</mac_deny>','<staticarp/>']:
        src=POOLS.replace('<range>',policy+'<range>',1)
        bad=migrate(src,base,**opts)
        assert ET.fromstring(bad['output']).find('.//subnet4/pools') is None and bad['skipped']
        dns=migrate(src,base.replace('<nat/>','<nat/><dnsmasq version="1.0.0"/>'),network=True)
        assert ET.fromstring(dns['output']).find('.//dhcp_ranges') is None
    restricted=POOLS.replace('</lan></dhcpd>', '''<pool><denyunknown/><range>
        <from>192.168.1.170</from><to>192.168.1.200</to></range></pool></lan></dhcpd>''')
    mixed=migrate(restricted,base,**opts)
    assert mixed['skipped'] and ET.fromstring(mixed['output']).findtext('.//subnet4/pools')==root.findtext('.//subnet4/pools')
    reserved=base.replace('<dhcp4 version="1.0.8"/>','''<dhcp4 version="1.0.8"><reservations>
        <reservation><ip_address>192.168.1.105</ip_address></reservation></reservations></dhcp4>''')
    existing=migrate(POOLS,reserved,**opts)
    assert ET.fromstring(existing['output']).findtext('.//subnet4/pools').splitlines() == [
        '192.168.1.101-192.168.1.104','192.168.1.106-192.168.1.119','192.168.1.122-192.168.1.149']
    cid=migrate(POOLS.replace('<mac>02:00:00:00:00:11</mac>','<cid>01:23:45</cid>'),base,**opts)
    assert cid['skipped'] and ET.fromstring(cid['output']).find('.//reservation/client_id') is None
    exhausted=migrate(POOLS.replace('150</to>','100</to>'),base,**opts)
    assert exhausted['skipped'] and ET.fromstring(exhausted['output']).find('.//subnet4/pools') is None
    return result['output']

ROUTING = """<pfsense><interfaces><wan><if>igb0</if><ipaddr>192.0.2.2</ipaddr><subnet>24</subnet>
<enable/><blockpriv/><blockbogons/></wan></interfaces>
<system><lb_use_sticky/></system><gateways><defaultgw4>Primary</defaultgw4>
<gateway_item><name>Primary</name><gateway>192.0.2.1</gateway><interface>wan</interface>
<monitor>203.0.113.22</monitor><dpinger_dont_add_static_route/><data_payload>32</data_payload>
<interval>2000</interval><loss_interval>5000</loss_interval><time_period>60000</time_period></gateway_item>
<gateway_item><name>Secondary</name><gateway>192.0.2.3</gateway><interface>wan</interface></gateway_item>
<gateway_group><name>Balanced</name><item>Primary|1|address</item><item>Secondary|1|address</item></gateway_group>
</gateways><filter><rule><type>pass</type><interface>lan</interface><source><network>lan</network></source>
<destination><any/></destination><gateway>Balanced</gateway><descr>Balanced web</descr></rule></filter></pfsense>"""


def check_routing(migrate):
    base=BASE.replace('<wan>', '<wan><enable>1</enable>').replace('<OPNsense>','<OPNsense><Gateways version="1.0.0"/>')
    staged=migrate(ROUTING,base,network=True)
    disabled=ET.fromstring(staged['output'])
    assert disabled.findtext('.//gateway_item/disabled')=='1' and disabled.find('.//gateway_group') is None
    assert disabled.find('.//rule/gateway') is None and staged['skipped']
    opts=dict(upstream=True,network=True,wanBlocks=True,enableGateways=True)
    result=migrate(ROUTING,base,**opts)
    assert not result['skipped'],result['skipped']
    root=ET.fromstring(result['output'])
    gw=root.find('.//gateway_item')
    for k,v in dict(interval='2',loss_interval='5',time_period='60',defaultgw='1',disabled='0',
                    monitor_noroute='1',data_length='32').items():
        assert gw.findtext(k)==v,k
    assert root.findtext('./interfaces/wan/blockpriv')=='1' and root.findtext('./interfaces/wan/blockbogons')=='1'
    assert root.findall('.//gateway_item')[1].findtext('monitor_disable')=='0'
    assert root.findtext('./gateways/gateway_group/poolopts')=='round-robin sticky-address'
    assert root.findtext('.//rule/gateway')=='Balanced'
    for timer in ('500','1500','30000'):
        skipped=migrate(ROUTING.replace('>2000<','>'+timer+'<'),base)
        output=ET.fromstring(skipped['output'])
        assert output.find('.//gateway_item/interval') is None and output.find('.//gateway_item/loss_interval') is None
        assert output.find('.//gateway_item/defaultgw') is None and output.find('.//wan/blockpriv') is None
    conflict=base.replace('<Gateways version="1.0.0"/>','''<Gateways version="1.0.0"><gateway_item>
      <name>Primary</name><interface>wan</interface><gateway>192.0.2.254</gateway>
      <defaultgw>1</defaultgw></gateway_item></Gateways>''')
    for policy in ('Primary','Balanced'):
        bad=migrate(ROUTING.replace('>Balanced</gateway>','>'+policy+'</gateway>'),conflict,**opts)
        assert ET.fromstring(bad['output']).find('.//rule/gateway') is None and bad['skipped']
    for address in ['192.0.2.2','192.0.2.255','192.0.2.0','198.51.100.1']:
        invalid=migrate(ROUTING.replace('192.0.2.3',address),base,**opts)
        assert ET.fromstring(invalid['output']).find('.//gateway_group') is None
    mixed=migrate(ROUTING.replace('192.0.2.3','2001:db8::3'),base,**opts)
    assert ET.fromstring(mixed['output']).find('.//gateway_group') is None and mixed['skipped']
    return result['output']

TRANSLATION = """<pfsense><nat><outbound><mode>hybrid</mode>
<rule><interface>wan</interface><ipprotocol>inet46</ipprotocol><protocol>tcp</protocol>
<source><network>lan</network></source><destination><any/></destination><dstport>443</dstport>
<tag>LabRequest</tag><tagged>LabInternal</tagged><descr>Web</descr></rule>
<rule><interface>wan</interface><source><network>2001:db8:77::/64</network></source>
<destination><any/></destination><target>2001:db8:78::</target><target_subnet>120</target_subnet></rule>
<rule><interface>wan</interface><source><network>192.168.1.0/24</network></source>
<destination><any/></destination><target>192.0.2.16</target><target_subnet>28</target_subnet></rule>
</outbound></nat><filter><rule><interface>lan</interface><type>block</type><protocol>icmp</protocol>
<icmptype>trace,maskreq,maskrep</icmptype><source><any/></source><destination><network>(self)</network></destination>
</rule></filter></pfsense>"""


def check_translation(migrate):
    base=BASE.replace('<nat/>','<nat><outbound><mode>automatic</mode></outbound></nat>')
    opts=dict(network=True,hybridNat=True)
    result=migrate(TRANSLATION,base,**opts)
    assert not result['skipped'],result['skipped']
    root=ET.fromstring(result['output'])
    assert root.findtext('nat/outbound/mode')=='hybrid'
    rules=root.findall('.//snatrules/rule')
    assert [r.findtext('ipprotocol') for r in rules]==['inet','inet6','inet6','inet']
    assert [r.findtext('target') for r in rules]==['wanip','wanip','2001:db8:78::/120','192.0.2.16/28']
    assert all(r.findtext('enabled')=='0' for r in rules)
    assert all(r.findtext('tag')=='LabRequest' and r.findtext('tagged')=='LabInternal' for r in rules[:2])
    assert root.findtext('.//rules/rule/destination_net')=='(self)'
    assert root.findtext('.//rules/rule/icmptype')=='trace,maskreq,maskrep'
    for src,target,options in [(TRANSLATION,base,{}),(TRANSLATION,base.replace('</outbound>','<rule/></outbound>'),opts),
                               (TRANSLATION.replace('hybrid','advanced'),base,opts)]:
        unchanged=migrate(src,target,**options)
        assert unchanged['skipped'] and ET.fromstring(unchanged['output']).findtext('nat/outbound/mode')=='automatic'
    for token,replacement in [('192.0.2.16','192.0.2.17'),('192.0.2.16','2001:db8::1'),
                              ('<target>192.0.2.16','<eimnat/><target>192.0.2.16'),
                              ('<target>192.0.2.16','<poolopts>unknown</poolopts><target>192.0.2.16')]:
        invalid=migrate(TRANSLATION.replace(token,replacement),base,**opts)
        assert invalid['skipped'] and len(ET.fromstring(invalid['output']).findall('.//snatrules/rule'))==3
    # A partial duplicate must leave the pair untouched.
    root.find('.//snatrules').remove(rules[0])
    collision=migrate(TRANSLATION,ET.tostring(root,encoding='unicode'),**opts)
    assert len(ET.fromstring(collision['output']).findall('.//snatrules/rule'))==3
    return result['output']

DNS_SETTINGS = """<pfsense><dnsmasq><enable/><interface>lan</interface><port>53053</port><strict_order/>
<no_private_reverse/><domain_needed/><regdhcpstatic/><strictbind/>
<hosts><host>labforward</host><domain>lab.test</domain><ip>192.168.1.54</ip></hosts></dnsmasq>
<unbound><enable/><active_interface>lo0,lan</active_interface><outgoing_interface>wan</outgoing_interface>
<msgcachesize>10</msgcachesize><disable_auto_added_host_entries/><hideidentity/>
<hosts><host>labresolve</host><domain>lab.test</domain><ip>192.168.1.55</ip></hosts></unbound></pfsense>"""


def check_dns_settings(migrate):
    dns='<dnsmasq version="1.0.9"><interface>lan</interface><port>53053</port><enable>1</enable></dnsmasq>'
    resolver='<unboundplus version="1.0.15"><general><enabled>1</enabled><port>53</port></general></unboundplus>'
    base=BASE.replace('<nat/>',dns).replace('<unboundplus version="1.0.15"/>',resolver)
    base=base.replace('<lan>','<lan><enable>1</enable>').replace('<wan>','<wan><enable>1</enable>')
    opts=dict(network=True,dnsBindings=True,forwarderSettings=True,resolverSettings=True,resolverMemory=True,publishHosts=True)
    result=migrate(DNS_SETTINGS,base,**opts)
    assert not result['skipped'],result['skipped']
    root=ET.fromstring(result['output'])
    assert root.findtext('.//unboundplus/general/active_interface')=='lan'
    assert root.findtext('.//unboundplus/general/outgoing_interface')=='wan'
    assert root.findtext('.//unboundplus/general/noregrecords')=='1'
    assert root.findtext('.//unboundplus/advanced/msgcachesize')=='10m'
    assert root.findtext('.//unboundplus/advanced/rrsetcachesize')=='20m'
    for key in ('strict_order','no_private_reverse','domain_needed','regdhcpstatic','strictbind'):
        assert root.findtext('dnsmasq/'+key)=='1'
    for selection in ('wan,lo0','lan','lo0','all','opt3,lo0','lan,lan,lo0'):
        bad=migrate(DNS_SETTINGS.replace('lo0,lan',selection),base,**opts)
        assert bad['skipped'] and ET.fromstring(bad['output']).find('.//general/active_interface') is None
    for change in ('<no_system_dns/>','<custom_options>example</custom_options>'):
        bad=migrate(DNS_SETTINGS.replace('<strict_order/>','<strict_order/>'+change),base,**opts)
        assert bad['skipped'] and ET.fromstring(bad['output']).find('dnsmasq/strict_order') is None
    conflict=migrate(DNS_SETTINGS,base.replace('53053','53'),**opts)
    assert ET.fromstring(conflict['output']).find('dnsmasq/domain_needed') is None
    for value in ['0','1024','4m','10.5']:
        bad=migrate(DNS_SETTINGS.replace('>10<','>'+value+'<'),base,**opts)
        assert bad['skipped'] and ET.fromstring(bad['output']).find('.//advanced/msgcachesize') is None
    defaults=ET.fromstring(migrate(DNS_SETTINGS,base)['output'])
    assert defaults.find('.//general/active_interface') is None and defaults.find('.//advanced/msgcachesize') is None
    return result['output']

NEIGHBOR = """<pfsense><dhcpd><lan><enable/><staticmap><mac>02:22:33:44:55:66</mac>
<ipaddr>192.168.1.44</ipaddr><hostname>fixedstation</hostname><arp_table_static_entry/>
</staticmap></lan></dhcpd></pfsense>"""


def check_neighbor(migrate):
    target=BASE.replace('<nat/>','<dnsmasq version="1.0.9"/>').replace('<lan>','<lan><enable>1</enable>')
    target=target.replace('<OPNsense>','<OPNsense><Interfaces><neighbors version="1.0.0"/></Interfaces>')
    opts=dict(network=True,staticNeighbors=True)
    result=migrate(NEIGHBOR,target,**opts)
    assert not result['skipped'],result['skipped']
    root=ET.fromstring(result['output'])
    assert root.findtext('.//neighbor/ipaddress')=='192.168.1.44'
    assert root.findtext('.//neighbor/etheraddr')=='02:22:33:44:55:66'
    assert ET.fromstring(migrate(NEIGHBOR,target,network=True)['output']).find('.//neighbor') is None
    for ip in ['192.168.1.1','192.168.1.255','10.1.1.1']:
        bad=migrate(NEIGHBOR.replace('192.168.1.44',ip),target,**opts)
        assert bad['skipped'] and ET.fromstring(bad['output']).find('.//neighbor') is None
    occupied=target.replace('<neighbors version="1.0.0"/>','''<neighbors version="1.0.0">
       <neighbor><etheraddr>02:22:33:44:55:66</etheraddr><ipaddress>192.168.1.22</ipaddress></neighbor></neighbors>''')
    bad=migrate(NEIGHBOR,occupied,**opts)
    assert bad['skipped'] and len(ET.fromstring(bad['output']).findall('.//neighbor'))==1
    return result['output']

TUNNELS = """<pfsense><interfaces><wan><if>igb0</if><enable/><ipaddr>192.0.2.10</ipaddr><subnet>24</subnet></wan>
<opt2><if>gre0</if><enable/><descr>LabGRE</descr></opt2>
<opt3><if>gif0</if><enable/><descr>LabGIF</descr></opt3></interfaces>
<gres><gre><if>wan</if><greif>gre0</greif><remote-addr>192.0.2.11</remote-addr>
<tunnel-local-addr>10.80.0.1</tunnel-local-addr><tunnel-remote-addr>10.80.0.2</tunnel-remote-addr>
<tunnel-remote-net>30</tunnel-remote-net><descr>GRE site</descr></gre></gres>
<gifs><gif><if>wan</if><gifif>gif0</gifif><remote-addr>192.0.2.12</remote-addr>
<tunnel-local-addr>2001:db8:80::1</tunnel-local-addr><tunnel-remote-addr>2001:db8:80::2</tunnel-remote-addr>
<tunnel-remote-net>64</tunnel-remote-net><link1/><descr>GIF site</descr></gif></gifs>
<filter><rule><interface>wan</interface><type>pass</type><protocol>ipv6</protocol>
<source><address>192.0.2.12</address></source><destination><network>wanip</network></destination></rule>
<rule><interface>wan</interface><type>pass</type><protocol>ipencap</protocol>
<source><address>192.0.2.13</address></source><destination><network>wanip</network></destination></rule>
</filter></pfsense>"""


def check_tunnels(migrate):
    base=BASE.replace('<wan>','<wan><enable>1</enable>').replace('<nat/>','<gres version="1.0.0"/><gifs version="1.0.0"/>')
    opts=dict(network=True,ipTunnels=True)
    result=migrate(TUNNELS,base,**opts)
    assert not result['skipped'],result['skipped']
    root=ET.fromstring(result['output'])
    assert root.findtext('interfaces/opt2/if')=='gre0' and root.findtext('interfaces/opt3/if')=='gif0'
    assert root.findtext('gres/gre/tunnel-local-addr')=='10.80.0.1'
    assert root.findtext('gifs/gif/link1')=='1' and root.findtext('gifs/gif/tunnel-remote-net')=='64'
    assert [r.findtext('protocol') for r in root.findall('.//rules/rule')]==['IPV6','IPENCAP']
    assert all(r.findtext('enabled')=='0' for r in root.findall('.//rules/rule'))
    no=migrate(TUNNELS,base,network=True)
    assert ET.fromstring(no['output']).find('gres/gre') is None
    repeat=migrate(TUNNELS,result['output'],**opts)
    assert repeat['skipped'] and len(ET.fromstring(repeat['output']).findall('gifs/gif'))==1
    for token,repl in [('10.80.0.2','10.80.0.1'),('192.0.2.11','not-a-host'),('>30<','>33<'),
                       ('</gre>','<link1/></gre>'),('</gre>','<tunnel-local-addr6>2001:db8::1</tunnel-local-addr6></gre>')]:
        bad=migrate(TUNNELS.replace(token,repl),base,**opts)
        assert bad['skipped'] and ET.fromstring(bad['output']).find('interfaces/opt2') is None
    occupied=base.replace('</interfaces>','<opt3><if>em4</if></opt3></interfaces>')
    assert ET.fromstring(migrate(TUNNELS,occupied,**opts)['output']).find('gifs/gif') is None
    return result['output']


def check_ddns(migrate):
    target=BASE.replace('<OPNsense>','<OPNsense><DynDNS version="1.5.1"/>')
    names={'dyndns':'dyndns2','ovh-dynhost':'ovh','noip-free':'noip','gandi-livedns':'gandi',
           'zoneedit':'zoneedit1','dnsomatic':'dns-o-matic','he-net-tunnelbroker':'he-net-tunnel',
           'easydns':'easydns','godaddy':'godaddy','he-net':'he-net','loopia':'loopia',
           'namecheap':'namecheap','porkbun':'porkbun','spdyn':'spdyn','strato':'strato'}

    def make(*providers):
        rows=''.join(f"""<dyndns><type>{p}</type><interface>wan</interface><host>VPN.Example.ORG.</host>
          <domainname>example.org</domainname><ttl>360</ttl><username>lab</username>
          <password>cHJpdmF0ZQ==</password></dyndns>""" for p in providers)
        return '<pfsense><dyndnses>'+rows+'</dyndnses></pfsense>'

    sample=migrate(make(*names),target)
    assert not sample['skipped'],sample['skipped']
    accounts=ET.fromstring(sample['output']).findall('.//accounts/account')
    assert [a.findtext('service') for a in accounts]==list(names.values())
    assert all(a.findtext('hostnames')=='vpn.example.org' and a.findtext('enabled')=='0' for a in accounts)
    assert 'private' not in sample['output'] and 'cHJpdmF0ZQ==' not in str(sample)
    for order in [('noip','noip-v6'),('noip-v6','noip')]:
        pair=migrate(make(*order),target,ddnsV6=True)
        assert not pair['skipped'],pair['skipped']
        grouped=ET.fromstring(pair['output']).findall('.//accounts/account')
        assert len(grouped)==2 and sum(a.findtext('checkip')=='web_ipify-ipv6' for a in grouped)==1
        duplicate=migrate(make(*order),pair['output'],ddnsV6=True)
        assert not duplicate['added'] and duplicate['skipped']
    for provider in ('cloudflare-v6','porkbun-v6','digitalocean-v6','easydns-v6','freedns-v6',
                     'gandi-livedns-v6','godaddy-v6','he-net-v6','noip-free-v6','spdyn-v6'):
        assert migrate(make(provider),target)['skipped']
        assert not migrate(make(provider),target,ddnsV6=True)['skipped']
    assert migrate(make('custom-v6'),target,ddnsV6=True)['skipped']
    extra=migrate(make('digitalocean-v6'),sample['output'],ddnsV6=True)
    assert not extra['skipped']
    return extra['output']


WAN_IDENTITY="""<pfsense><system><global-v6duid>0A:00:00:03:00:01:02:11:22:33:44:55</global-v6duid>
<dhcp6norelease/><disablechecksumoffloading/><disablesegmentationoffloading>on</disablesegmentationoffloading>
<disablelargereceiveoffloading>1</disablelargereceiveoffloading></system>
<interfaces><lan><if>igb1</if><ipaddr>192.168.1.1</ipaddr><subnet>24</subnet><ipaddrv6>track6</ipaddrv6>
<track6-interface>wan</track6-interface><track6-prefix-id>12</track6-prefix-id></lan>
<wan><if>igb0</if><ipaddr>dhcp</ipaddr><ipaddrv6>dhcp6</ipaddrv6>
<dhcp6-ia-pd-len>8</dhcp6-ia-pd-len><dhcp6-ia-pd-send-hint/><dhcp6prefixonly/></wan>
</interfaces></pfsense>"""


def check_wan_identity(migrate):
    model='OPNsense/Interfaces/settings'
    base=BASE.replace('<OPNsense>','<OPNsense><Interfaces><settings version="1.0.0"></settings></Interfaces>')
    opts=dict(network=True,dynamic6=True,clientIdentity=True,offload=True)
    raw=ET.fromstring(WAN_IDENTITY).findtext('system/global-v6duid')
    duid=raw[6:].lower()
    def settings(result):
        return ET.fromstring(result['output']).find(model)
    result=migrate(WAN_IDENTITY,base,**opts)
    assert not result['skipped'],result['skipped']
    s=settings(result)
    assert s.findtext('dhcp6_duid')==duid
    for k in ['dhcp6_norelease','disablechecksumoffloading','disablesegmentationoffloading','disablelargereceiveoffloading']:
        assert s.findtext(k)=='1'
    assert duid not in str([result[k] for k in ['added','skipped','audit']]).lower()
    assert not any('global-v6duid' in x for x in result['manual'])
    assert len(settings(migrate(WAN_IDENTITY,base,network=True,dynamic6=True)))==0
    for key in ('network','dynamic6','clientIdentity'):
        off=settings(migrate(WAN_IDENTITY,base,**{**opts,key:False}))
        assert off.find('dhcp6_duid') is None and off.find('dhcp6_norelease') is None
    for good in [duid,'00:01:00:01:12:34:56:78:02:11:22:33:44:55','00:02:00:00:00:01:af','00:04'+':ab'*16]:
        assert settings(migrate(WAN_IDENTITY.replace(raw,good),base,**opts)).findtext('dhcp6_duid')==good
    for bad in [raw[3:],raw[:-3],raw.replace('0A:00','0A:01'),duid.replace('00:01','00:04'),
                '00:02:00:00:00:01','00:04'+':ab'*15,duid.replace('55','ZZ'),'00:02'+':ab'*129]:
        r=migrate(WAN_IDENTITY.replace(raw,bad),base,**opts)
        assert r['skipped'] and settings(r).find('dhcp6_duid') is None and settings(r).find('dhcp6_norelease') is None
    other=duid[:-2]+'99'
    existing=base.replace('</settings>',f'<dhcp6_duid>{other}</dhcp6_duid></settings>')
    conflict=settings(migrate(WAN_IDENTITY,existing,**opts))
    assert conflict.findtext('dhcp6_duid')==other and conflict.find('dhcp6_norelease') is None
    for target in [base.replace('</wan>','<dhcp6-duid>custom</dhcp6-duid></wan>'),
                   base.replace('</settings>','<disableipv6>1</disableipv6></settings>'),
                   base.replace('</interfaces>','<opt1><ipaddrv6>dhcp6</ipaddrv6></opt1></interfaces>')]:
        assert settings(migrate(WAN_IDENTITY,target,**opts)).find('dhcp6_duid') is None
    assert settings(migrate(WAN_IDENTITY.replace('>12<','>256<'),base,**opts)).find('dhcp6_duid') is None
    off=WAN_IDENTITY.replace('>on<','>off<')
    assert settings(migrate(off,base,**opts)).find('disablesegmentationoffloading') is None
    return result['output']


NAT_ALGORITHMS = TRANSLATION.replace('<target>192.0.2.16', '<poolopts>source-hash</poolopts>'
    '<source_hash_key>0x0123456789abcdef0123456789abcdef</source_hash_key><target>192.0.2.16').replace(
    '<target>2001:db8:78::', '<poolopts>random sticky-address</poolopts><target>2001:db8:78::')


def check_nat_algorithms(migrate):
    base=BASE.replace('<nat/>','<nat><outbound><mode>hybrid</mode></outbound></nat>')
    def rules(result):
        return ET.fromstring(result['output']).findall('.//snatrules/rule')
    key='0x0123456789abcdef0123456789abcdef'
    original=base
    base=original.replace('Filter version="1.0.5"','Filter version="1.0.6"')
    for unsupported in [original,original.replace(' version="1.0.5"',''),original.replace('1.0.5','1.0.bad')]:
        skipped=migrate(NAT_ALGORITHMS,unsupported,natKeys=True,natPools=True)
        assert len(rules(skipped))==(2 if '<Filter version=' in unsupported else 0) and key not in str(skipped) and skipped['skipped']
    unconfirmed=migrate(NAT_ALGORITHMS,base,natKeys=True)
    assert len(rules(unconfirmed))==2 and key not in str(unconfirmed)
    result=migrate(NAT_ALGORITHMS,base,natKeys=True,natPools=True)
    assert not result['skipped'],result['skipped']
    entries=rules(result)
    assert entries[-1].findtext('poolopts_sourcehashkey')==key
    assert entries[-2].findtext('poolopts')=='random sticky-address'
    assert all(r.findtext('enabled')=='0' for r in entries)
    assert key not in str({k:v for k,v in result.items() if k!='output'})
    protected=migrate(NAT_ALGORITHMS,base,natPools=True)
    assert key not in str(protected) and len(rules(protected))==3 and protected['skipped']
    for orig,repl in [(key,'0xAB'),('source-hash','random'),('>28<','>32<'),(key,'0X'+key[2:])]:
        bad=migrate(NAT_ALGORITHMS.replace(orig,repl),base,natKeys=True,natPools=True)
        assert len(rules(bad))==3 and bad['skipped']
    for algorithm in ['round-robin','round-robin sticky-address','bitmask','source-hash','random','random sticky-address']:
        src=TRANSLATION.replace('<target>192.0.2.16',f'<poolopts>{algorithm}</poolopts><target>192.0.2.16')
        assert rules(migrate(src,base,natPools=True))[-1].findtext('poolopts')==algorithm
        alias=src.replace('192.0.2.16</target><target_subnet>28</target_subnet>','LabPool</target>').replace(
            '<nat>','<aliases><alias><name>LabPool</name><type>host</type><address>192.0.2.16 192.0.2.17</address></alias></aliases><nat>')
        assert len(rules(migrate(alias,base,natPools=True)))==(4 if algorithm.startswith('round-robin') else 3)
    return result['output']


FLOATING = """<pfsense><filter><rule><type>block</type><floating>yes</floating><interface>any</interface>
<direction>any</direction><ipprotocol>inet46</ipprotocol><protocol>tcp/udp</protocol>
<source><any/></source><destination><any/><port>7654</port></destination><descr>Test block</descr></rule>
<rule><type>pass</type><interface>lan</interface><protocol>udp</protocol><statetimeout>220</statetimeout>
<source><network>lan</network></source><destination><address>192.0.2.9</address><port>123</port></destination></rule>
<rule><type>pass</type><interface>lan</interface><protocol>tcp/udp</protocol><statetimeout>90</statetimeout>
<source><network>lan</network></source><destination><address>192.0.2.10</address><port>53</port></destination></rule>
</filter></pfsense>"""


def check_floating(migrate):
    def rules(result):
        return ET.fromstring(result['output']).findall('.//Filter/rules/rule')
    no=migrate(FLOATING,BASE)
    assert len(rules(no))==2 and no['skipped']
    yes=migrate(FLOATING,BASE,floatingAll=True)
    assert not yes['skipped'],yes['skipped']
    all_if,udp,both=rules(yes)
    assert not all_if.findtext('interface') and all_if.findtext('direction')=='any'
    assert all_if.findtext('quick')=='0' and all_if.findtext('action')=='block'
    assert all(r.findtext('enabled')=='0' for r in rules(yes))
    assert udp.find('statetimeout') is None and udp.findtext('udp-multiple')=='220'
    assert both.findtext('statetimeout')==both.findtext('udp-multiple')=='90'
    for a,b in [('<floating>yes</floating>',''),('<interface>any</interface>',''),
                ('>any</interface>','>lan,any</interface>'),('<direction>any</direction>',''),
                ('>220<','>0<'),('>220<','>2147483648<'),('>udp<','>any<')]:
        bad=migrate(FLOATING.replace(a,b),BASE,floatingAll=True)
        assert len(rules(bad))==2 and bad['skipped'],(a,b)
    single=migrate(FLOATING.replace('>any</interface>','>lan</interface>'),BASE)
    assert any('priority' in item for item in single['added'])
    empty=migrate(FLOATING.replace('>any</interface>','></interface>'),BASE,floatingAll=True)
    assert len(rules(empty))==3 and not rules(empty)[0].findtext('interface')
    sample='<pfsense><nat>'+forward('','192.168.1.13').replace('</rule>','<natreflection>default</natreflection></rule>')+'</nat></pfsense>'
    assert not migrate(sample,BASE)['skipped']
    assert migrate(sample.replace('default','enable'),BASE)['skipped']
    return yes['output']


WAN_PROVIDER = WAN_IDENTITY.replace('<wan>','''<wan><spoofmac>02:AA:00:00:00:81</spoofmac>
<dhcprejectfrom>192.0.2.11, 192.0.2.12</dhcprejectfrom><dhcpvlanenable/><dhcpcvpt>vo</dhcpcvpt>
<dhcp6vlanenable/><dhcp6cvpt>bk</dhcp6cvpt>''')


def check_provider(migrate):
    base=BASE.replace('<wan>', '<wan><enable>1</enable>')
    opts=dict(network=True,ispDhcp=True,wanMac=True,dynamic6=True)
    def wan(result):
        return ET.fromstring(result['output']).find('interfaces/wan')
    result=migrate(WAN_PROVIDER,base,**opts)
    assert not result['skipped'],result['skipped']
    out=wan(result)
    assert out.findtext('spoofmac')=='02:aa:00:00:00:81'
    assert out.findtext('dhcprejectfrom')=='192.0.2.11,192.0.2.12'
    assert out.findtext('dhcpvlanprio')=='5' and out.findtext('dhcp6vlanprio')=='0'
    for disabled in [dict(network=True),dict(ispDhcp=True,wanMac=True)]:
        skipped=wan(migrate(WAN_PROVIDER,base,**disabled))
        assert all(skipped.find(key) is None for key in ('spoofmac','dhcpvlanprio','dhcp6vlanprio','dhcprejectfrom'))
    for old,new,key in [('02:AA','01:AA','spoofmac'),('02:AA:00:00:00:81','00:00:00:00:00:00','spoofmac'),
                        ('igb0','vlan01','spoofmac'),('>vo<','>bad<','dhcpvlanprio'),
                        ('192.0.2.12','192.0.2.999','dhcprejectfrom'),('192.0.2.12','192.0.2.11','dhcprejectfrom'),
                        ('>12<','>256<','dhcp6vlanprio')]:
        bad=migrate(WAN_PROVIDER.replace(old,new),base,**opts)
        assert bad['skipped'] and wan(bad).find(key) is None,(old,new,bad['skipped'])
    for key,v in [('spoofmac','02:aa:00:00:00:82'),('dhcpvlanprio','3'),('dhcprejectfrom','192.0.2.19')]:
        keep=base.replace('</wan>',f'<{key}>{v}</{key}></wan>')
        assert wan(migrate(WAN_PROVIDER,keep,**opts)).findtext(key)==v
    return result['output']


CLIENT_TIMERS = """<pfsense><interfaces><wan><enable/><if>igb0</if><ipaddr>dhcp</ipaddr>
<adv_dhcp_config_advanced>yes</adv_dhcp_config_advanced><dhcphostname>edge</dhcphostname>
<adv_dhcp_pt_timeout>60</adv_dhcp_pt_timeout><adv_dhcp_pt_retry>15</adv_dhcp_pt_retry>
<adv_dhcp_pt_initial_interval>2</adv_dhcp_pt_initial_interval><adv_dhcp_pt_reboot>8</adv_dhcp_pt_reboot>
<adv_dhcp_pt_backoff_cutoff>6</adv_dhcp_pt_backoff_cutoff><adv_dhcp_pt_select_timeout>0</adv_dhcp_pt_select_timeout>
<adv_dhcp_request_options>routers,domain-name-servers,subnet-mask</adv_dhcp_request_options>
<adv_dhcp_required_options>subnet-mask</adv_dhcp_required_options>
<adv_dhcp_send_options>dhcp-client-identifier "synthetic-id",dhcp-class-identifier 01:02:03:04</adv_dhcp_send_options>
</wan></interfaces></pfsense>"""


def check_client_timers(migrate):
    opts=dict(network=True,dhcpAdvanced=True)
    def wan(result):
        return ET.fromstring(result['output']).find('interfaces/wan')
    result=migrate(CLIENT_TIMERS,BASE,**opts)
    assert not result['skipped'],result['skipped']
    output=wan(result)
    assert output.findtext('adv_dhcp_config_advanced')=='1'
    assert output.findtext('adv_dhcp_pt_select_timeout')=='0'
    assert output.findtext('adv_dhcp_request_options')=='routers, domain-name-servers, subnet-mask'
    assert output.findtext('adv_dhcp_send_options')=='dhcp-client-identifier "synthetic-id", dhcp-class-identifier 01:02:03:04'
    assert 'synthetic-id' not in str({k:v for k,v in result.items() if k!='output'})
    assert 'synthetic-id' not in str(migrate(CLIENT_TIMERS,BASE,network=True))
    for token,repl in [('>60<','>12.5<'),('>15<','>86401<'),('routers,','bogus,'),
                       ('synthetic-id','bad;statement'),('01:02:03:04','12; other'),
                       ('dhcp-class-identifier','dhcp-client-identifier'),
                       ('</wan>','<adv_dhcp_config_file_override>yes</adv_dhcp_config_file_override></wan>'),
                       ('</wan>','<adv_dhcp_option_modifiers>custom</adv_dhcp_option_modifiers></wan>'),
                       ('</wan>','<dhcprejectfrom>192.0.2.1</dhcprejectfrom></wan>')]:
        bad=migrate(CLIENT_TIMERS.replace(token,repl),BASE,**opts)
        assert bad['skipped'] and not wan(bad).findall('adv_dhcp_pt_retry'),(token,bad['skipped'])
    existing=BASE.replace('</wan>','<adv_dhcp_pt_retry>11</adv_dhcp_pt_retry></wan>')
    keep=wan(migrate(CLIENT_TIMERS,existing,**opts))
    assert keep.findtext('adv_dhcp_pt_retry')=='11' and keep.find('adv_dhcp_config_advanced') is None
    return result['output']


def resolver_block(config):
    from base64 import b64encode
    data=b64encode(config.encode()).decode()
    return f'<pfsense><unbound><enable/><custom_options>{data}</custom_options></unbound></pfsense>'


CUSTOM_RESOLVER=resolver_block("""# Test cache settings
server:
  serve-expired: yes
  serve-expired-ttl: 600
  serve-expired-reply-ttl: 15
  serve-expired-ttl-reset: no
  serve-expired-client-timeout: 1500
  cache-max-negative-ttl: 300
  discard-timeout: 1900
  harden-below-nxdomain: yes
  extended-statistics: yes
""")


def check_custom_resolver(migrate):
    def advanced(result):
        return ET.fromstring(result['output']).find('.//unboundplus/advanced')
    result=migrate(CUSTOM_RESOLVER,BASE,resolverCustom=True)
    assert not result['skipped'],result['skipped']
    fields=advanced(result)
    assert len(fields)==9 and fields.findtext('serveexpiredreplyttl')=='15'
    assert fields.findtext('extendedstatistics')=='1' and fields.findtext('serveexpiredttlreset')=='0'
    assert fields.findtext('cachemaxnegativettl')=='300' and fields.findtext('discardtimeout')=='1900'
    assert advanced(migrate(CUSTOM_RESOLVER,BASE)) is None
    plain='<pfsense><unbound><enable/><dnsrecordcache/></unbound></pfsense>'
    assert advanced(migrate(plain,BASE,resolverSettings=True)).findtext('serveexpired')=='1'
    for v in ['serve-expired: no','serve-expired-ttl: 0','cache-max-negative-ttl: 9999999',
              'harden-below-nxdomain: no','local-data: "private.example A 192.0.2.1"','include: "other.conf"','other: yes']:
        src=resolver_block('server:\nserve-expired: yes\n'+v)
        bad=migrate(src,BASE,resolverCustom=True)
        assert bad['skipped'] and advanced(bad) is None and 'private.example' not in str(bad)
    bad=migrate(resolver_block('server:\nserve-expired-ttl: 30'),BASE,resolverCustom=True)
    assert bad['skipped'] and advanced(bad) is None
    return result['output']


QINQ="""<pfsense><interfaces><lan><if>igb1</if><ipaddr>192.168.1.1</ipaddr><subnet>24</subnet></lan>
<opt2><if>igb1.200.45</if><enable/><descr>Inner45</descr><ipaddr>10.45.0.1</ipaddr><subnet>24</subnet></opt2>
</interfaces><qinqs><qinqentry><if>igb1</if><tag_type>stag</tag_type><tag>200</tag>
<members>44 45</members><descr>Provider</descr><vlanif>igb1.200</vlanif></qinqentry></qinqs>
<vlans><vlan><if>igb1</if><tag>400</tag><tag_type>stag</tag_type><pcp>4</pcp></vlan></vlans>
</pfsense>"""


def check_stacked(migrate):
    base=BASE.replace('<nat/>','<vlans version="1.0.0"/><nat/>')
    opts=dict(network=True,qinq=True,assignVlan=True)
    def tree(res):
        return ET.fromstring(res['output'])
    result=migrate(QINQ,base,**opts)
    assert not result['skipped'],result['skipped']
    out=tree(result)
    single,outer,a,b=out.findall('vlans/vlan')
    assert single.findtext('proto')==outer.findtext('proto')=='802.1ad'
    assert all(t.findtext('proto')=='802.1q' and t.findtext('if')==outer.findtext('vlanif') for t in (a,b))
    assert out.findtext('interfaces/opt2/if')==b.findtext('vlanif')
    assert out.findtext('interfaces/opt2/ipaddr')=='10.45.0.1'
    assert tree(migrate(QINQ.replace('stag','ctag'),base,**opts)).findtext('vlans/vlan[2]/proto')=='802.1q'
    assert len(tree(migrate(QINQ,result['output'],**opts)).findall('vlans/vlan'))==4
    for bad in ['44 44','44 4095','0 45','44-45','44 bogus',' '.join(map(str,range(1,258)))]:
        test=tree(migrate(QINQ.replace('44 45',bad),base,**opts))
        assert len(test.findall('vlans/vlan'))==1 and test.find('interfaces/opt2') is None
    occupied=base.replace('</interfaces>','<opt2><if>em2</if><ipaddr>10.11.0.1</ipaddr></opt2></interfaces>')
    for flags in (opts,dict(network=True,assignVlan=True)):
        assert tree(migrate(QINQ,occupied,**flags)).findtext('interfaces/opt2/ipaddr')=='10.11.0.1'
    return result['output']


def pf_encoded(text):
    from base64 import b64encode
    return b64encode(text.encode()).decode()


DNSBL = """<pfsense><installedpackages><pfblockerngdnsblsettings><config><suppression>ALLOW</suppression></config>
</pfblockerngdnsblsettings><pfblockerngdnsbl><config><aliasname>Ads</aliasname><action>unbound</action>
<row><header>Lab</header><format>auto</format><state>Enabled</state><url>https://feed.example.org/data.txt</url></row>
<custom>CUSTOM</custom></config></pfblockerngdnsbl></installedpackages></pfsense>""".replace(
    'ALLOW',pf_encoded('ok.example.org\r\n.safe.example.org')).replace(
    'CUSTOM',pf_encoded('Ads.example.org # sample\r\nads.example.org\n# comment\ntracker.example.org'))


def check_dnsbl(migrate):
    def policies(result):
        return ET.fromstring(result['output']).findall('./OPNsense/unboundplus/dnsbl/blocklist')
    result=migrate(DNSBL,BASE,dnsbl=True)
    policy,=policies(result)
    assert policy.get('uuid') and policy.findtext('enabled')=='0'
    assert policy.findtext('blocklists')=='ads.example.org,tracker.example.org'
    assert policy.findtext('lists')=='https://feed.example.org/data.txt'
    assert policy.findtext('allowlists')=='^ok[.]example[.]org$,^(?:.*[.])?safe[.]example[.]org$'
    assert 'data.txt' not in str({k:v for k,v in result.items() if k!='output'})
    assert not policies(migrate(DNSBL,BASE))
    assert not migrate(DNSBL,result['output'],dnsbl=True)['added']
    assert not policies(migrate(DNSBL,BASE.replace('<unboundplus version="1.0.15"/>',''),dnsbl=True))
    for orig,new in [('https:','http:'),('feed.example.org','127.0.0.1'),('feed.example.org','user:SECRET@host.org'),
                     ('data.txt','data.txt?key=SECRET'),('data.txt','../SECRET'),('Enabled','Hold'),('auto','rsync'),
                     ('unbound','Disabled'),('<custom>','<custom>!'),('<custom>','<custom>'+pf_encoded('*.example.org')+'</custom><custom>'),
                     (pf_encoded('ok.example.org\r\n.safe.example.org'),pf_encoded('.*.example.org'))]:
        bad=migrate(DNSBL.replace(orig,new),BASE,dnsbl=True)
        assert bad['skipped'] and not policies(bad) and 'SECRET' not in str(bad)
    return result['output']


HAPROXY = """<pfsense><installedpackages><haproxy><ha_backends><item><name>Web</name><type>http</type>
<status>active</status><backend_serverpool>App</backend_serverpool><forwardfor>yes</forwardfor>
<a_extaddr><item><extaddr>custom</extaddr><extaddr_custom>192.168.1.1</extaddr_custom>
<extaddr_port>8080</extaddr_port></item></a_extaddr></item></ha_backends>
<ha_pools><item><name>App</name><balance>leastconn</balance><check_type>Basic</check_type>
<ha_servers><item><name>Primary</name><status>active</status><address>192.168.1.10</address>
<port>80</port><weight>40</weight><maxconn>20</maxconn></item>
<item><name>Spare</name><status>backup</status><address>192.168.1.11</address><port>8080</port>
</item></ha_servers></item></ha_pools></haproxy></installedpackages></pfsense>"""


def check_haproxy(migrate):
    base=BASE.replace('</OPNsense>','<HAProxy version="5.0.0"><general><enabled>0</enabled></general></HAProxy></OPNsense>')
    def graph(result):
        return ET.fromstring(result['output']).find('./OPNsense/HAProxy')
    result=migrate(HAPROXY,base,haProxy=True)
    root=graph(result)
    front=root.find('frontends/frontend')
    pool=root.find('backends/backend')
    servers=root.findall('servers/server')
    assert len(servers)==2 and all(x.findtext('enabled')=='0' for x in [front,pool,*servers])
    assert front.findtext('bind')=='192.168.1.1:8080' and front.findtext('defaultBackend')==pool.get('uuid')
    assert pool.findtext('linkedServers').split(',')==[s.get('uuid') for s in servers]
    assert pool.findtext('healthCheck')==root.find('healthchecks/healthcheck').get('uuid')
    assert servers[1].findtext('mode')=='backup' and servers[0].findtext('weight')=='40'
    assert not migrate(HAPROXY,result['output'],haProxy=True)['added']
    assert not migrate(HAPROXY,base)['added']
    assert not migrate(HAPROXY,BASE,haProxy=True)['added']
    assert not migrate(HAPROXY,base.replace('>0<','>1<'),haProxy=True)['added']
    tcp=HAPROXY.replace('http','tcp').replace('yes','no').replace('Basic','none')
    alt=graph(migrate(tcp,base,haProxy=True))
    assert alt.findtext('backends/backend/mode')=='tcp' and alt.find('healthchecks') is None
    for old,new in [('>backup<','>inactive<'),('>Spare<','>Primary<'),('>40<','>257<'),('>Basic<','>HTTP<'),
                    ('>App<','>Web<'),('>192.168.1.1<','>0.0.0.0<'),('>http<','>https<'),
                    ('</a_extaddr>','</a_extaddr><advanced>SECRET</advanced>'),
                    ('<weight>','<ssl>yes</ssl><weight>'),('<extaddr>','<extaddr_ssl>yes</extaddr_ssl><extaddr>')]:
        bad=migrate(HAPROXY.replace(old,new),base,haProxy=True)
        assert bad['skipped'] and graph(bad).find('.//*[@uuid]') is None and 'SECRET' not in str(bad)
    return result['output']


def check_alias_source(migrate):
    src="""<pfsense><aliases><alias><name>NetList</name><type>urltable</type><url>https://example.org/list.txt</url>
    <address/><updatefreq>7</updatefreq></alias><alias><name>Online</name><type>url</type>
    <aliasurl>https://example.org/live.txt</aliasurl><address>192.0.2.1</address></alias></aliases></pfsense>"""
    result=migrate(src,BASE)
    entries=ET.fromstring(result['output']).findall('.//aliases/alias')
    assert [a.findtext('content') for a in entries]==['https://example.org/list.txt','https://example.org/live.txt']
    assert entries[0].findtext('updatefreq')=='7' and all(a.findtext('enabled')=='0' for a in entries)
    assert 'live.txt' not in str({k:v for k,v in result.items() if k!='output'})
    for old,new in [('<address/>','<address>https://other.example.org</address>'),
                    ('<url>','<url>https://other.example.org</url><url>'),('list.txt','list.txt?SECRET'),
                    ('<aliasurl>','<aliasurl>bad</aliasurl><aliasurl>')]:
        bad=migrate(src.replace(old,new),BASE)
        assert len(bad['added'])==1 and bad['skipped'] and 'SECRET' not in str(bad)
    return result['output']


PF_LISTS="""<pfsense><installedpackages><pfblockernglistsv4><config><aliasname>Sample</aliasname>
<action>Alias_Native</action><cron>Weekly</cron><custom>VFOUR</custom><row><format>auto</format>
<state>Enabled</state><header>Lab</header><url>https://example.org/net.txt</url></row>
</config></pfblockernglistsv4><pfblockernglistsv6><config><aliasname>Only</aliasname>
<action>Deny_Inbound</action><custom>VSIX</custom></config></pfblockernglistsv6></installedpackages></pfsense>""".replace(
    'VFOUR',pf_encoded('192.0.2.0/24 # Example\n198.51.100.1')).replace('VSIX',pf_encoded('2001:db8::/32'))


def check_pf_lists(migrate):
    def aliases(r):
        return {x.findtext('name'):x for x in ET.fromstring(r['output']).findall('.//aliases/alias')}
    result=migrate(PF_LISTS,BASE,pfLists=True)
    table=aliases(result)
    assert len(table)==4 and all(x.findtext('enabled')=='0' for x in table.values())
    assert table['pfB_Sample_v4'].findtext('content').splitlines()==['pfB_Sample_v4_1','pfB_Sample_v4_2']
    assert table['pfB_Sample_v4_2'].findtext('updatefreq')=='7'
    assert table['pfB_Only_v6'].findtext('content')=='2001:db8::/32'
    assert not aliases(migrate(PF_LISTS,BASE))
    assert not migrate(PF_LISTS,result['output'],pfLists=True)['added']
    for old,new in [('https:','http:'),('Weekly','Never'),('Enabled','Flex'),('Alias_Native','Disabled'),
                    ('net.txt','net.txt?SECRET'),('<custom>','<custom>!')]:
        bad=migrate(PF_LISTS.replace(old,new),BASE,pfLists=True)
        assert bad['skipped'] and not any('Sample' in n for n in aliases(bad)) and 'SECRET' not in str(bad)
    for value in ['192.0.2.1','2001:db8::1/64','!2001:db8::1','2001:db8::/129']:
        bad=migrate(PF_LISTS.replace(pf_encoded('2001:db8::/32'),pf_encoded(value)),BASE,pfLists=True)
        assert bad['skipped'] and 'pfB_Only_v6' not in aliases(bad)
    return result['output']
