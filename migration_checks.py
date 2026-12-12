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
    return root


def check_migrations(migrate):
    return [ET.tostring(check_ha(migrate), encoding='unicode'),check_plugins(migrate),check_admin(migrate)]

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
