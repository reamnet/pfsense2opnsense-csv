"""Run with Python, Playwright and Chromium installed."""
import csv
import os
import shutil
from pathlib import Path
import xml.etree.ElementTree as ET
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from threading import Thread
from playwright.sync_api import sync_playwright

source = b"""<pfsense><dhcpd><lan><staticmap><mac>02:ab:00:11:22:33</mac>
<ipaddr>192.168.1.10</ipaddr><hostname>printer</hostname></staticmap>
</lan></dhcpd><aliases><alias><type>port</type><name>web_ports</name>
<address>80 443</address></alias></aliases></pfsense>"""
target = b"""<opnsense><system><hostname>keep</hostname></system>
<interfaces><lan/></interfaces><dnsmasq version="1.0.9"/>
<OPNsense><Firewall><Alias version="1.0.1"><aliases/></Alias></Firewall></OPNsense></opnsense>"""

with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=shutil.which('chromium'))
    page = browser.new_page()
    server = ThreadingHTTPServer(('127.0.0.1', 0), SimpleHTTPRequestHandler)
    Thread(target=server.serve_forever, daemon=True).start()
    errors=[]
    page.on('pageerror',lambda error: errors.append(str(error)))
    page.set_default_timeout(5000)
    page.goto(f'http://127.0.0.1:{server.server_port}/')
    assert not errors, errors
    page.click('#sample')
    page.click('#convert')
    with page.expect_download() as event:
        page.click('#result button.primary')
    with event.value.path().open() as f:
        rows = list(csv.DictReader(f))
        assert len(rows) == 2 and rows[0]['hostname'] == 'nas'
    def upload(i, data):
        page.locator('input[type=file]').nth(i).set_input_files(
            dict(name='backup.xml', mimeType='application/xml', buffer=data))
    upload(0,source)
    upload(1,target)
    page.click('#convert')
    page.wait_for_selector('#result h2, #error:not(:empty)')
    assert '2 ready' in page.inner_text('article'), page.inner_text('article')
    with page.expect_download() as event:
        page.click('#result button.primary')
    merged = event.value.path().read_bytes()
    original_merge = merged
    root = ET.fromstring(merged)
    assert root.findtext('system/hostname') == 'keep'
    assert root.findtext('dnsmasq/hosts/ip') == '192.168.1.10'
    assert root.findtext('.//alias/content') == '80\n443'
    upload(1,merged)
    page.click('#convert')
    page.wait_for_selector('text=0 ready')
    assert '2 skipped' in page.inner_text('article')
    assert not page.locator('#result button.primary').count()
    upload(0,b'<pfsense>')
    page.click('#convert')
    page.wait_for_selector('#error:not(:empty)')
    assert not page.locator('#result button.primary').count()
    data = 'MAC Address,IP Address,Description\n02-00-00-00-00-04,192.168.0.10,"office, east"\nbad,127.0.0.1,bad'
    result = page.evaluate('s=>migrate(s,null)', data)
    assert len(result['skipped']) == 1 and '"office, east"' in result['output']
    page.set_viewport_size({'width':375,'height':812})
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
    full = """<pfsense>
    <system><hostname>edge</hostname><domain>home.arpa</domain><timezone>UTC</timezone>
    <user><password>SECRET</password></user></system>
    <interfaces><lan><if>igb1</if><ipaddr>192.168.1.1</ipaddr><subnet>24</subnet></lan></interfaces>
    <vlans><vlan><if>igb1</if><tag>50</tag></vlan></vlans>
    <dhcpd><lan><enable/><range><from>192.168.1.20</from><to>192.168.1.40</to></range></lan></dhcpd>
    <dnsmasq><hosts><host>lab</host><domain>home.arpa</domain><ip>192.168.1.5</ip></hosts></dnsmasq>
    <unbound><hosts><host>nas</host><domain>home.arpa</domain><ip>192.168.1.6</ip></hosts></unbound>
    <wol><wolentry><interface>lan</interface><mac>02:00:00:00:00:01</mac></wolentry></wol>
    <syslog><remoteserver>192.168.1.7:514</remoteserver></syslog>
    <gateways><gateway_item><interface>lan</interface><name>VPN</name><gateway>192.168.1.9</gateway></gateway_item></gateways>
    <staticroutes><route><network>10.0.0.0/8</network><gateway>VPN</gateway></route></staticroutes>
    <filter><rule><type>block</type><interface>lan</interface><source><network>lan</network></source>
    <destination><any/></destination></rule></filter>
    <nat><rule><interface>wan</interface><protocol>tcp</protocol><source><any/></source>
    <destination><network>wanip</network><port>443</port></destination><target>192.168.1.10</target></rule></nat>
    <unexpected><secret>SECRET</secret></unexpected></pfsense>"""
    base = """<opnsense><system><hostname>keep</hostname></system><interfaces>
    <lan><if>em1</if><ipaddr>10.0.0.1</ipaddr><subnet>24</subnet><ipaddrv6>2001:db8::1</ipaddrv6><subnetv6>64</subnetv6></lan><wan><if>em0</if></wan></interfaces>
    <vlans version="1.0.0"/><dnsmasq version="1.0.9"/><wol version="1.0.0"/>
    <staticroutes version="1.0.1"/><nat/><OPNsense><Firewall><Filter version="1.1.7"/></Firewall>
    <unboundplus version="1.0.16"/><Syslog version="1.0.0"/><Gateways version="1.0.0"/></OPNsense></opnsense>"""
    merged = page.evaluate('([s,t])=>migrate(s,t,{identity:true,network:true})',[full,base])
    assert merged['skipped'] == ['Local account #1 — select disabled local accounts to include this setting']
    assert 'SECRET' not in str(merged)
    assert '/unexpected/secret × 1' in merged['manual']
    root = ET.fromstring(merged['output'])
    for path, expected in {
        'system/hostname':'edge','interfaces/lan/if':'em1','interfaces/lan/ipaddr':'192.168.1.1',
        'vlans/vlan/if':'em1','dnsmasq/dhcp_ranges/start_addr':'192.168.1.20',
        'dnsmasq/hosts/host':'lab','.//unboundplus/hosts/host/hostname':'nas',
        'wol/wolentry/interface':'lan','.//Syslog/destinations/destination/enabled':'0',
        './/Gateways/gateway_item/disabled':'1','staticroutes/route/enabled':'0',
        './/Filter/rules/rule/enabled':'0','.//Filter/rules/rule/action':'block',
        'nat/rule/disabled':'1','nat/rule/destination/network':'wanip'
    }.items():
        assert root.findtext(path)==expected, path
    upload(0,full.encode())
    upload(1,base.encode())
    page.click('#convert')
    with page.expect_download() as event:
        page.click('#result button.link')
    report = event.value.path().read_text()
    assert '/unexpected/secret' in report and 'SECRET' not in report
    assert 'matching linked pass rules' in report
    with page.expect_download() as event:
        page.get_by_text('Download field comparison CSV').click()
    with event.value.path().open() as f:
        audit_rows={r['Source field']:r for r in csv.DictReader(f)}
    assert audit_rows['/unexpected/secret']['Status']=='Review'
    assert audit_rows['/filter/rule/source/network']['Status']=='Mapped'
    assert 'SECRET' not in str(audit_rows)
    with page.expect_download() as event:
        page.click('#result button.primary')
    default = ET.parse(event.value.path())
    assert default.findtext('system/hostname')=='keep'
    assert default.findtext('interfaces/lan/ipaddr')=='10.0.0.1'
    assert default.find('dnsmasq/dhcp_ranges') is None
    blocked = page.evaluate('([s,t])=>migrate(s,t)',[full.replace('<type>block','<sched>night</sched><type>block'),base])
    assert ET.fromstring(blocked['output']).find('.//Filter/rules/rule') is None
    assert any('sched' in reason for reason in blocked['skipped'])
    # Exercise interdependent models together using synthetic data only.
    import base64
    import json
    import zlib

    def encoded(data):
        return base64.b64encode(data).decode()

    graph = b'<rrd><version>0003</version></rrd>'
    compressed = encoded(zlib.compress(graph, wbits=-15))
    public = encoded(b'p'*32)
    private = encoded(b'k'*32)
    crt = encoded(b'-----BEGIN CERTIFICATE-----\naGVsbG8=\n-----END CERTIFICATE-----')
    advanced = f"""<pfsense>
    <system><user><name>staff</name><uid>2005</uid><password>SECRET</password></user><group><name>labteam</name><member>2005</member></group></system>
    <widgets><sequence>system_information:col1:show,interfaces:col2:show</sequence></widgets>
    <dhcpd><lan><enable/><range><from>10.0.0.20</from><to>10.0.0.100</to></range>
    <staticmap><ipaddr>10.0.0.12</ipaddr><mac>02:00:00:00:00:01</mac></staticmap></lan></dhcpd>
    <dhcpdv6><lan><enable/><range><from>2001:db8::10</from><to>2001:db8::20</to></range>
    <staticmap><ipaddrv6>2001:db8::5</ipaddrv6><duid>00:01:00:02:00:03</duid></staticmap></lan></dhcpdv6>
    <dnshaper><queue><name>in</name><bandwidth><item><bw>50</bw><bwscale>Mb</bwscale></item></bandwidth>
    <queue><weight>5</weight><name>guest</name></queue></queue></dnshaper>
    <shaper><queue><interface>lan</interface><bandwidth>100</bandwidth><bandwidthtype>Mb</bandwidthtype></queue></shaper>
    <captiveportal><guest><interface>lan</interface><timeout>60</timeout></guest></captiveportal>
    <dyndnses><dyndns><interface>wan</interface><type>cloudflare</type><host>lab</host><domainname>example.org</domainname>
    <password>SECRET</password></dyndns></dyndnses>
    <snmpd><syslocation>office</syslocation><rocommunity>SECRET</rocommunity></snmpd>
    <sysctl><item><tunable>kern.ipc.somaxconn</tunable><value>2048</value></item></sysctl>
    <cron><item><minute>0</minute><hour>3</hour><mday>*</mday><month>*</month><wday>7</wday><command>/etc/rc.update_bogons.sh</command></item></cron>
    <dnsmasq><domainoverrides><domain>lab.test</domain><ip>10.0.0.2</ip></domainoverrides></dnsmasq>
    <unbound><domainoverrides><domain>corp.test</domain><ip>10.0.0.3@853</ip><forward_tls_upstream/><tls_hostname>dns.corp.test</tls_hostname></domainoverrides></unbound>
    <dhcrelay><interface>wan</interface><server>10.0.0.4</server></dhcrelay>
    <virtualip><vip><mode>ipalias</mode><subnet>10.0.0.11</subnet><subnet_bits>32</subnet_bits><interface>lan</interface></vip></virtualip>
    <ca><refid>64cafe1234567</refid><crt>{crt}</crt><prv>SECRET</prv></ca>
    <cert><refid>64cafe1234568</refid><caref>64cafe1234567</caref><crt>{encoded(base64.b64decode(crt).replace(b'aGVsbG8=',b'd29ybGQ='))}</crt></cert>
    <installedpackages><package><name>haproxy</name></package><wireguard>
    <tunnels><item><name>wg0</name><listenport>51820</listenport><privatekey>{private}</privatekey><publickey>{public}</publickey>
    <addresses><row><address>10.1.0.1</address><mask>24</mask></row></addresses></item></tunnels>
    <peers><item><tun>wg0</tun><descr>client</descr><publickey>{encoded(b'c'*32)}</publickey>
    <allowedips><row><address>10.1.0.2</address><mask>32</mask></row></allowedips></item></peers></wireguard></installedpackages>
    <ipsec><phase1><ikeid>1</ikeid><iketype>ikev2</iketype><remote-gateway>vpn.example.org</remote-gateway>
    <authentication_method>pre_shared_key</authentication_method><myid_type>fqdn</myid_type><myid_data>home.example.net</myid_data>
    <peerid_type>fqdn</peerid_type><peerid_data>vpn.example.org</peerid_data><dpd_delay>10</dpd_delay><rekey_time>3000</rekey_time>
    <encryption><item><encryption-algorithm><name>aes</name><keylen>256</keylen></encryption-algorithm>
    <hash-algorithm>sha256</hash-algorithm><prf-algorithm>sha256</prf-algorithm><dhgroup>14</dhgroup></item></encryption>
    <startaction>trap</startaction><closeaction>start</closeaction><pre-shared-key>SECRET</pre-shared-key></phase1><phase2><ikeid>1</ikeid><mode>tunnel</mode>
    <encryption-algorithm-option><name>aes128gcm</name><keylen>128</keylen></encryption-algorithm-option>
    <pfsgroup>14</pfsgroup><rekey_time>2400</rekey_time>
    <localid><type>network</type><address>10.0.0.0</address><netbits>24</netbits></localid>
    <remoteid><type>address</type><address>192.0.2.5</address></remoteid></phase2></ipsec>
    <openvpn><openvpn-client><caref>64cafe1234567</caref><auth_user>lab</auth_user><auth_pass>SECRET</auth_pass>
    <data_ciphers>AES-256-GCM,AES-128-GCM</data_ciphers><data_ciphers_fallback>AES-256-CBC</data_ciphers_fallback>
    <route_no_pull>yes</route_no_pull><route_no_exec>yes</route_no_exec><remote_cert_tls/><digest>SHA256</digest><remote_network>192.0.2.0/24</remote_network><server_addr>vpn.example.org</server_addr><server_port>1194</server_port></openvpn-client>
    <openvpn-server><ping_method>keepalive</ping_method><keepalive_interval>10</keepalive_interval><keepalive_timeout>60</keepalive_timeout>
    <dns_server1>192.0.2.5</dns_server1><dns_server2>2001:db8::a</dns_server2><ntp_server1>192.0.2.2</ntp_server1>
    <client2client>yes</client2client><push_register_dns>yes</push_register_dns><duplicate_cn/><maxclients>12</maxclients><dns_domain>lab.test</dns_domain>
    <certref>64cafe1234568</certref><topology>subnet</topology><tunnel_network>10.9.0.0/24</tunnel_network></openvpn-server></openvpn>
    <schedules><schedule><name>Work</name><timerange><position>1,2,3</position><hour>09:00-17:00</hour></timerange></schedule></schedules>
    <nat><outbound><rule><interface>wan</interface><source><network>lan</network></source><destination><any/></destination></rule></outbound>
    <onetoone><interface>wan</interface><external>192.0.2.3</external><source><address>10.0.0.8</address></source><destination><any/></destination></onetoone></nat>
    <voucher><guest><roll><number>1</number><count>5</count><minutes>30</minutes></roll></guest></voucher>
    <rrddata><rrddatafile><filename>wan.rrd</filename><xmldata>{compressed}</xmldata></rrddatafile></rrddata></pfsense>"""
    destination = base.replace('</system>', '<user><name>root</name><uid>0</uid></user></system>').replace(
        '<nat/>','<nat/><schedules/><sysctl version="1.0.2"/><virtualip version="1.0.1"/>').replace(
        '</OPNsense>',"""<Kea><dhcp4 version="1.0.8"><subnets><subnet4 uuid="a"><subnet_id>1</subnet_id><interface>lan</interface>
        <subnet>10.0.0.0/24</subnet></subnet4></subnets></dhcp4>
        <dhcp6 version="1.0.3"><subnets><subnet6 uuid="b"><subnet_id>1</subnet_id><interface>lan</interface>
        <subnet>2001:db8::/64</subnet></subnet6></subnets></dhcp6></Kea>
        <TrafficShaper version="1.0.3"/><captiveportal version="1.0.6"/><DynDNS version="1.5.1"/>
        <netsnmp><general version="1.0.7"><enabled>0</enabled></general></netsnmp><cron version="1.0.4"/>
        <DHCRelay version="1.0.1"/><wireguard><client version="1.0.0"/><server version="1.0.1"/></wireguard>
        <OpenVPN version="1.0.1"/><Swanctl version="1.0.0"/><IPsec version="1.0.5"/></OPNsense>""")
    def migrate(source, target, **opts):
        return page.evaluate('([s,t,o])=>migrate(s,t,o)',[source,target,opts])
    locked = migrate(advanced,destination)
    assert private not in str(locked) and crt not in locked['output']
    assert 'SECRET' not in str(locked)
    assert not ET.fromstring(locked['output']).findall('.//Instance')
    tls_key = encoded(b'-----BEGIN OpenVPN Static key V1-----\n'+b'1234abcd'*64+b'\n-----END OpenVPN Static key V1-----')
    secure = migrate(advanced.replace('<remote_cert_tls/>',f'<tls>{tls_key}</tls><tls_type>crypt</tls_type>'),destination,trust=True,keys=True,credentials=True)
    secure_xml = ET.fromstring(secure['output'])
    assert secure_xml.findtext('.//preSharedKey/Key')=='SECRET'
    assert secure_xml.findtext('.//preSharedKey/remote_ident')=='vpn.example.org'
    assert secure_xml.findtext('.//Swanctl/locals/local/id')=='home.example.net'
    assert secure_xml.findtext('.//Swanctl/remotes/remote/auth')=='psk'
    assert secure_xml.findtext('.//Connection/proposals')=='aes256-sha256-modp2048'
    assert secure_xml.findtext('.//child/esp_proposals')=='aes128gcm16-modp2048'
    assert secure_xml.findtext('.//child/rekey_time')=='2400'
    assert secure_xml.findtext('.//child/start_action')=='trap'
    assert secure_xml.findtext('.//child/close_action')=='start'
    ov = secure_xml.find('.//OpenVPN')
    assert ov.findtext('.//Instance/various_flags')=='route-nopull,route-noexec'
    vpn_server = ov.find(".//Instance[role='server']")
    assert vpn_server.findtext('various_flags')=='client-to-client,duplicate-cn'
    assert vpn_server.findtext('various_push_flags')=='register-dns'
    assert vpn_server.findtext('dns_servers')=='192.0.2.5,2001:db8::a'
    assert vpn_server.findtext('ntp_servers')=='192.0.2.2'
    assert vpn_server.findtext('keepalive_timeout')=='60'
    assert vpn_server.findtext('maxclients')=='12'
    assert vpn_server.findtext('enabled')=='0'
    for before,after in [('<keepalive_timeout>60','<keepalive_timeout>19'), ('<dns_server1>192.0.2.5','<dns_server1>invalid')]:
        bad = migrate(advanced.replace(before,after),destination,trust=True)
        assert ET.fromstring(bad['output']).find(".//Instance[role='server']") is None
    assert ov.findtext('.//Instance/tls_key') == ov.find('.//StaticKey').get('uuid')
    assert ov.findtext('.//StaticKey/mode')=='crypt' and ov.findtext('.//Instance/password')=='SECRET'
    assert 'SECRET' not in str({k:v for k,v in secure.items() if k!='output'})
    assert 'missing destination model' in str(migrate(advanced,base)['skipped'])
    migrated = migrate(advanced,destination,network=True,accounts=True,dashboard=True,tuning=True,trust=True,keys=True,kea4=True)
    assert not migrated['skipped'], migrated['skipped']
    assert 'SECRET' not in str(migrated)
    assert private not in str(migrated['added'])
    root = ET.fromstring(migrated['output'])
    for path,expected in {
        'system/user[2]/disabled':'1','sysctl/item/value':'2048','virtualip/vip/subnet':'10.0.0.11',
        './/dhcp4/reservations/reservation/subnet':'a','.//dhcp6/reservations/reservation/subnet':'b',
        './/subnet4/pools':'10.0.0.20-10.0.0.100','.//subnet6/pools':'2001:db8::10-2001:db8::20',
        './/TrafficShaper/pipes/pipe/bandwidth':'50','.//TrafficShaper/pipes/pipe[2]/bandwidth':'100',
        './/captiveportal/zones/zone/hardtimeout':'60','.//DynDNS/accounts/account/hostnames':'lab.example.org',
        './/netsnmp/general/syslocation':'office','.//cron/jobs/job/command':'filter update bogons',
        'dnsmasq/domainoverrides/ip':'10.0.0.2','.//unboundplus/dots/dot/type':'dot',
        'system/group/member':'3000','.//Instance/ca':'64cafe1234567','.//Instance[2]/cert':'64cafe1234568',
        './/Instance/data-ciphers':'AES-256-GCM,AES-128-GCM','.//Instance/route':'192.0.2.0/24',
        'ca/refid':'64cafe1234567','.//wireguard/server/servers/server/privkey':private,
        './/OpenVPN/Instances/Instance/remote':'vpn.example.org:1194','.//Instance[2]/server':'10.9.0.0/24',
        './/Swanctl/children/child/local_ts':'10.0.0.0/24','schedules/schedule/timerange/hour':'09:00-17:00',
        './/snatrules/rule/target':'wanip','.//onetoone/rule/external':'192.0.2.3'
    }.items():
        assert root.findtext(path)==expected, path
    assert all(e.text=='0' for e in root.findall('.//enabled')
               if e not in root.findall('.//Swanctl/locals/local/enabled') + root.findall('.//Swanctl/remotes/remote/enabled'))
    for ref,item in [('.//queues/queue/pipe','.//pipes/pipe'),('.//Swanctl/children/child/connection','.//Connections/Connection'),
                     ('.//wireguard/server/servers/server/peers','.//wireguard/client/clients/client'),
                     ('.//DHCRelay/relays/destination','.//DHCRelay/destinations')]:
        assert root.findtext(ref)==root.find(item).attrib['uuid']
    assert json.loads(base64.b64decode(root.findtext('system/user/dashboard')))['widgets'][0]['id']=='systeminformation'
    assert migrated['extras']['vouchers']==[dict(group='guest-1',count=5,validityMinutes=30)]
    assert migrated['extras']['packages']==['haproxy → os-haproxy']
    assert page.evaluate('s=>unpackRRD(s)',compressed)==graph.decode()
    upload(0,advanced.encode())
    upload(1,destination.encode())
    page.click('#convert')
    page.wait_for_selector('#result button.primary')
    page.click('#options summary')
    page.check('#keys')
    assert not page.locator('#result button.primary').count()
    page.click('#convert')
    with page.expect_download() as event:
        page.get_by_text('Download migration report').click()
    report=event.value.path().read_text()
    assert 'SECRET' not in report and private not in report
    with page.expect_download() as event:
        page.get_by_text('Download voucher reissue plan',exact=False).click()
    assert json.loads(event.value.path().read_text())[0]['count']==5
    page.get_by_text('Historical graph exports',exact=False).click()
    with page.expect_download() as event:
        page.get_by_text('wan.rrd.xml').click()
    assert event.value.path().read_bytes()==graph
    dual_source = """<pfsense>
    <system><timeservers>pool.ntp.org</timeservers><dnsserver>192.0.2.20</dnsserver></system>
    <interfaces><lan><if>igb1</if><ipaddr>10.0.0.1</ipaddr><subnet>24</subnet>
      <ipaddrv6>2001:db8::1</ipaddrv6><subnetv6>64</subnetv6></lan></interfaces>
    <gateways><gateway_item><name>GW6</name><gateway>2001:db8::3</gateway><interface>lan</interface></gateway_item>
    <gateway_group><name>GROUP</name><item>GW6|1|address</item></gateway_group></gateways>
    <staticroutes><route><network>2001:db8:ffff::/64</network><gateway>GW6</gateway></route></staticroutes>
    <dhcpd><lan><dnsserver>10.0.0.9</dnsserver><domain>example.org</domain></lan></dhcpd>
    <dhcpdv6><lan><dnsserver>2001:db8::9</dnsserver></lan></dhcpdv6>
    <laggs><lagg><laggif>lagg0</laggif><members>igb2,igb3</members><proto>lacp</proto><lacptimeout>fast</lacptimeout><lagghash>l2,l3</lagghash></lagg></laggs>
    <bridges><bridged><bridgeif>bridge1</bridgeif><members>opt1,opt2</members><enablestp/><proto>rstp</proto><stp>opt1,opt2</stp><private>opt2</private><maxage>20</maxage><fwdelay>15</fwdelay></bridged></bridges>
    <aliases><alias><name>outer</name><type>host</type><address>inner 10.0.0.20</address></alias>
    <alias><name>inner</name><type>host</type><address>2001:db8::4</address></alias>
    <alias><name>links</name><type>mac</type><address>02:00:00:00:00:01</address></alias></aliases>
    <filter><rule><type>block</type><ipprotocol>inet6</ipprotocol><interface>lan</interface>
    <source><network>lan</network></source><destination><address>2001:db8::5</address></destination></rule></filter>
    <unbound><hosts><host>ipv6</host><domain>example.org</domain><ip>2001:db8::7</ip></hosts></unbound></pfsense>"""
    dual_target=destination.replace('</interfaces>',"""<opt1><if>igc4</if></opt1><opt2><if>igc5</if></opt2></interfaces>
       <gateways/><laggs version="1.0.0"/><bridges version="1.0.0"/>""").replace('</Firewall>','<Alias version="1.0.1"/></Firewall>')
    dual=migrate(dual_source,dual_target,identity=True,network=True,kea4=True,bridging=True,physical='igb2=igc2, igb3=igc3')
    assert len(dual['skipped'])==1 and 'enabled members' in dual['skipped'][0],dual['skipped']
    root=ET.fromstring(dual['output'])
    for path,expected in {
        'interfaces/lan/ipaddrv6':'2001:db8::1','.//Filter/rules/rule/ipprotocol':'inet6',
        './/aliases/alias/content':'2001:db8::4\n10.0.0.20','.//unboundplus/hosts/host/rr':'AAAA',
        'staticroutes/route/gateway':'GW6',
        'system/dnsserver':'192.0.2.20','system/timeservers':'pool.ntp.org',
        'laggs/lagg/lacp_fast_timeout':'1','laggs/lagg/lagghash':'l2,l3',
        'bridges/bridged/enablestp':'1','bridges/bridged/stp':'opt1,opt2','bridges/bridged/private':'opt2',
        'laggs/lagg/members':'igc2,igc3','bridges/bridged/members':'opt1,opt2',
        './/subnet6/option_data/dns_servers':'2001:db8::9','.//subnet4/option_data/domain_name':'example.org'
    }.items():
        assert root.findtext(path)==expected,path
    cycle=migrate(dual_source.replace('inner 10.0.0.20','outer'),dual_target)
    assert any('circular' in x for x in cycle['skipped'])
    assert ET.fromstring(cycle['output']).find('bridges/bridged') is None
    assert ET.fromstring(cycle['output']).find('laggs/lagg') is None
    assert any('no approved equivalent' in x for x in migrate(advanced.replace('/etc/rc.update_bogons.sh','CUSTOM'),destination)['skipped'])
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
    # pfSense ignores package addresses once a tunnel is assigned an interface.
    assigned = advanced.replace('<system>', '''<interfaces>
    <opt1><if>tun_wg0</if><ipaddr>10.66.0.1</ipaddr><subnet>24</subnet>
    <ipaddrv6>fd00:62::1</ipaddrv6><subnetv6>64</subnetv6><mtu>1380</mtu></opt1>
    </interfaces><system>''').replace('wg0', 'tun_wg0').replace('tun_tun_wg0','tun_wg0')
    assigned = assigned.replace('<item><name>tun_wg0', '<item><enabled>yes</enabled><name>tun_wg0')
    psk = encoded(b's'*32)
    assigned = assigned.replace('<item><tun>', f'''<item><enabled>yes</enabled>
    <presharedkey>{psk}</presharedkey><endpoint>vpn.example.org</endpoint>
    <port>51000</port><persistentkeepalive>25</persistentkeepalive><tun>''')
    empty_addr = assigned.replace('<addresses><row><address>10.1.0.1</address><mask>24</mask></row></addresses>', '')
    wg_target = destination.replace('<wireguard>', '<wireguard><general version="0.0.1"><enabled>0</enabled></general>')
    for data in [assigned, empty_addr]:
        out = migrate(data, wg_target, keys=True, assignWG=True, activateWG=True, wgRoutes=True)
        assert not any('WireGuard' in row for row in out['skipped'])
        assert psk not in str(out['added']) and private not in str(out['added'])
        root = ET.fromstring(out['output'])
        inst = root.find('.//servers/server')
        peer = root.find('.//clients/client')
        assert inst.findtext('peers') == peer.get('uuid')
        assert inst.findtext('tunneladdress')=='10.66.0.1/24,fd00:62::1/64'
        assert inst.findtext('mtu')=='1380' and inst.findtext('disableroutes')=='0'
        assert inst.findtext('enabled')==peer.findtext('enabled')==root.findtext('.//wireguard/general/enabled')=='1'
        assert root.findtext('interfaces/opt1/if')=='wg0' and root.find('interfaces/opt1/ipaddr') is None
        for field,expected in [('psk',psk),('serveraddress','vpn.example.org'),('serverport','51000'),('keepalive','25')]:
            assert peer.findtext(field)==expected
    def with_routes(*prefixes):
        rows=''.join(f'<row><address>{a}</address><mask>{bits}</mask></row>'
                     for a,bits in (item.split('/') for item in prefixes))
        return assigned.replace('<row><address>10.1.0.2</address><mask>32</mask></row>',rows)
    split4=with_routes('128.0.0.0/1','0.0.0.0/1')
    split6=with_routes('c000::/2','::/1','8000::/2')
    assert ET.fromstring(migrate(split4,wg_target,keys=True)['output']).findtext('.//server/disableroutes')=='1'
    # A gap remains in both families, even with overlapping subnets and a high IPv6 host.
    part=with_routes('::/1','8000::/2','ffff:ffff:ffff:ffff:ffff:ffff:ffff:ffff/128',
                     '128.0.0.0/1','128.0.0.0/2','0.0.0.0/2')
    assert ET.fromstring(migrate(part,wg_target,keys=True,wgRoutes=True)['output']).findtext('.//server/disableroutes')=='0'
    named=assigned.replace('<name>tun_wg0','<descr>Office VPN</descr><name>tun_wg0')
    assert ET.fromstring(migrate(named,wg_target,keys=True,assignWG=True)['output']).findtext('interfaces/opt1/descr')=='Office VPN'
    full_target=wg_target.replace('<wan><if>em0</if>','<wan><if>em0</if><enable>1</enable><ipaddr>192.0.2.9</ipaddr><subnet>24</subnet>')
    wg_full=with_routes('0.0.0.0/0','::/0').replace('vpn.example.org','192.0.2.11')
    stage=dict(keys=True,wgFull=True,wgRoutes=True)
    staged=migrate(wg_full,full_target,**stage)
    tree=ET.fromstring(staged['output'])
    assert tree.findtext('.//server/disableroutes')=='0'
    assert tree.findtext('.//servers/server/enabled')==tree.findtext('.//clients/client/enabled')=='0'
    assert tree.findtext('.//wireguard/general/enabled')=='0'
    assert tree.findtext('.//client/tunneladdress')=='0.0.0.0/0,::/0'
    pin='<route><enabled>1</enabled><network>198.51.100.2/32</network><gateway>Edge</gateway></route>'
    dest=ET.fromstring(full_target)
    dest.find('staticroutes').append(ET.fromstring(pin))
    dest.find('.//Gateways').append(ET.fromstring('<gateway_item><name>Edge</name><ipprotocol>inet</ipprotocol><interface>wan</interface><gateway>192.0.2.1</gateway><disabled>0</disabled></gateway_item>'))
    pinned=ET.tostring(dest,encoding='unicode')
    remote=wg_full.replace('192.0.2.11','198.51.100.2')
    assert any('WAN host route' in item for item in migrate(remote,pinned,**stage)['added'])
    for sample,target,extra in [(wg_full,full_target,dict(activateWG=True)),(wg_full,full_target,dict(wgRoutes=False)),
        (remote,full_target,{}),(remote,pinned.replace('<disabled>0','<disabled>1'),{}),
        (wg_full,wg_target,{}),(wg_full.replace('192.0.2.11','vpn.example.org'),full_target,{}),
        (wg_full.replace('192.0.2.11','192.0.2.255'),full_target,{}),(wg_full.replace('192.0.2.11','192.0.2.9'),full_target,{})]:
        try:
            migrate(sample,target,**{**stage,**extra})
        except Exception as exc:
            assert 'tunnel' in str(exc).lower(),str(exc)
        else:
            raise AssertionError('Unsafe wg_full tunnel accepted')
    hop_src = assigned.replace('10.1.0.2</address>', '10.66.0.2</address>').replace(
        '</opt1>', '<gateway>PeerNext</gateway></opt1>').replace('</pfsense>', """<gateways>
        <gateway_item><name>PeerNext</name><gateway>10.66.0.2</gateway><interface>opt1</interface></gateway_item>
        </gateways></pfsense>""")
    hop_opts = dict(keys=True,assignWG=True,wgGateway=True,activateWG=True)
    hop_result = migrate(hop_src,wg_target,**hop_opts)
    hop_tree = ET.fromstring(hop_result['output'])
    assert hop_tree.findtext('.//servers/server/gateway')=='10.66.0.2',hop_result['skipped']
    assert hop_tree.findtext('.//servers/server/disableroutes')=='1'
    assert hop_tree.findtext('.//gateway_item/disabled')=='1'
    for incompatible in [hop_src.replace('10.66.0.2</gateway>',ip+'</gateway>') for ip in ['10.66.0.1','10.66.0.3','10.0.0.5']]:
        bad=migrate(incompatible,wg_target,**hop_opts)
        assert ET.fromstring(bad['output']).find('.//servers/server/gateway') is None
    point=hop_src.replace('>24</subnet>', '>32</subnet>').replace('vpn.example.org','192.0.2.55').replace(
        '<name>PeerNext</name>', '<nonlocalgateway/><name>PeerNext</name>')
    offlink=migrate(point,wg_target,wgRemote=True,**hop_opts)
    assert ET.fromstring(offlink['output']).findtext('.//server/gateway')=='10.66.0.2'
    for src,option in [(point,False),(point.replace('<nonlocalgateway/>',''),True),
                       (point.replace('192.0.2.55','vpn.example.org'),True)]:
        assert ET.fromstring(migrate(src,wg_target,wgRemote=option,**hop_opts)['output']).find('.//server/gateway') is None
    for ambiguous in [point.replace('192.0.2.55','10.66.0.2'),point.replace('10.66.0.2','10.0.0.9')]:
        try:
            migrate(ambiguous,wg_target,wgRemote=True,**hop_opts)
        except Exception as err:
            assert 'conflicts' in str(err)
        else:
            raise AssertionError('Unsafe WireGuard next hop accepted')
    auto=migrate(hop_src,wg_target,wgRoutes=True,**hop_opts)
    assert ET.fromstring(auto['output']).find('.//servers/server/gateway') is None
    occupied = wg_target.replace('</interfaces>', '<opt1><if>em4</if><ipaddr>10.32.0.1</ipaddr></opt1></interfaces>')
    root = ET.fromstring(migrate(assigned, occupied, network=True, keys=True, assignWG=True)['output'])
    assert root.findtext('interfaces/opt1/if')=='em4'
    assert root.findtext('interfaces/opt1/ipaddr')=='10.32.0.1'
    assert root.findtext('.//servers/server/enabled')=='0'
    assert root.findtext('.//servers/server/disableroutes')=='1'
    assert psk not in str(migrate(assigned,wg_target))
    for corrupt,reason in [
        (assigned.replace('10.1.0.2</address><mask>32','0.0.0.0</address><mask>0'),'default route'),
        (split4,'default route'),(split6,'default route'),
        (assigned.replace(psk,'bad-key'),'all peers mapped')
    ]:
        try:
            migrate(corrupt,wg_target,keys=True,activateWG=True,wgRoutes=True)
        except Exception as e:
            assert reason in str(e)
        else:
            raise AssertionError('Expected activation to stop')
    home = """<pfsense>
    <interfaces>
      <wan><if>igb0</if><ipaddr>dhcp</ipaddr><dhcphostname>edge</dhcphostname></wan>
      <lan><if>igb1</if><ipaddr>10.100.0.1</ipaddr><subnet>24</subnet><mtu>1500</mtu>
        <ipaddrv6>2001:db8:22::1</ipaddrv6><subnetv6>64</subnetv6></lan>
      <opt2><if>igb1.23</if><enable/><ipaddr>10.23.0.1</ipaddr><subnet>24</subnet><descr>Guest</descr></opt2>
    </interfaces>
    <vlans><vlan><if>igb1</if><tag>23</tag><vlanif>igb1.23</vlanif><descr>Guest</descr></vlan></vlans>
    <dhcpd><lan><enable/><defaultleasetime>7200</defaultleasetime>
      <gateway>10.100.0.1</gateway><domain>home.arpa</domain><dnsserver>10.100.0.1</dnsserver><dnsserver>10.100.0.2</dnsserver>
      <range><from>10.100.0.10</from><to>10.100.0.90</to></range>
      <pool><range><from>10.100.0.111</from><to>10.100.0.130</to></range></pool>
      <staticmap><mac>02:00:00:00:11:23</mac><hostname>test</hostname><domain>home.arpa</domain><ipaddr>10.100.0.9</ipaddr></staticmap>
    </lan></dhcpd>
    <dhcpdv6><lan><enable/><range><from>2001:db8:22::20</from><to>2001:db8:22::40</to></range>
      <staticmap><duid>00:01:00:02:00:03</duid><ipaddrv6>2001:db8:22::7</ipaddrv6></staticmap>
    </lan></dhcpdv6>
    <dnsmasq><hosts><host>edge</host><domain>home.arpa</domain><ip>10.100.0.1,2001:db8:22::1</ip>
      <aliases><item><host>router</host><domain>home.arpa</domain></item></aliases></hosts></dnsmasq>
    <unbound><hosts><host>printer</host><domain>home.arpa</domain><ip>10.100.0.5,2001:db8:22::5</ip>
      <aliases><item><host>print</host><domain>home.arpa</domain></item></aliases></hosts></unbound>
    <gateways><gateway_item><name>FOO</name><interface>lan</interface><gateway>10.100.0.66</gateway>
      <monitor>192.0.2.1</monitor><weight>2</weight><latencylow>50</latencylow><latencyhigh>200</latencyhigh>
    </gateway_item></gateways></pfsense>"""
    fresh=base.replace('<dnsmasq version="1.0.9"/>','''<dnsmasq version="1.0.9">
    <dhcp_ranges uuid="range1"><interface>lan</interface><start_addr>192.168.1.100</start_addr>
    <end_addr>192.168.1.199</end_addr></dhcp_ranges></dnsmasq>''').replace('</OPNsense>',
      '<Kea><dhcp4 version="1.0.8"/><dhcp6 version="1.0.3"/></Kea></OPNsense>')
    opt=dict(network=True,assignVlan=True,linkSettings=True,newKea=True,replacePool=True)
    home_dns=migrate(home,fresh,**opt)
    assert 'existing lan pool' in str(migrate(home,fresh,network=True)['skipped'])
    assert 'existing lan pool' in str(migrate(home,fresh.replace('<end_addr>','<set_tag>custom</set_tag><end_addr>'),**opt)['skipped'])
    assert not home_dns['skipped'], home_dns['skipped']
    tree=ET.fromstring(home_dns['output'])
    assert tree.findtext('interfaces/opt2/if')==tree.findtext('vlans/vlan/vlanif')
    assert tree.findtext('interfaces/opt2/ipaddr')=='10.23.0.1'
    assert tree.findtext('interfaces/wan/dhcphostname')=='edge'
    assert tree.findtext('interfaces/lan/mtu')=='1500'
    assert tree.findtext('dnsmasq/dhcp_ranges/lease_time')=='7200'
    assert tree.findtext('dnsmasq/dhcp_ranges[2]/end_addr')=='10.100.0.130'
    assert tree.findtext('dnsmasq/dhcp_options[option="6"]/value')=='10.100.0.1,10.100.0.2'
    assert tree.findtext('dnsmasq/hosts[2]/cnames')=='router.home.arpa'
    assert tree.findtext('dnsmasq/hosts/domain')=='home.arpa'
    assert tree.findtext('.//unboundplus/aliases/alias/host')==tree.find('.//unboundplus/hosts/host').get('uuid')
    assert tree.findtext('.//unboundplus/hosts/host[2]/rr')=='AAAA'
    assert tree.findtext('.//gateway_item/weight')=='2'
    existing=fresh.replace('</interfaces>','<opt2><if>em9</if><ipaddr>192.0.2.1</ipaddr></opt2></interfaces>')
    assert ET.fromstring(migrate(home,existing,**opt)['output']).findtext('interfaces/opt2/ipaddr')=='192.0.2.1'
    home_kea=migrate(home,fresh,kea4=True,**opt)
    tree=ET.fromstring(home_kea['output'])
    assert tree.findtext('.//dhcp4/general/interfaces')=='lan'
    assert tree.findtext('.//subnet4/subnet_id')=='1'
    assert tree.findtext('.//subnet4/subnet')=='10.100.0.0/24'
    assert tree.findtext('.//subnet6/subnet')=='2001:db8:22::/64'
    assert tree.findtext('.//subnet4/pools')=='10.100.0.10-10.100.0.90\n10.100.0.111-10.100.0.130'
    assert tree.findtext('.//dhcp4/reservations/reservation/subnet')==tree.find('.//subnet4').get('uuid')
    assert tree.findtext('.//dhcp6/reservations/reservation/subnet')==tree.find('.//subnet6').get('uuid')
    assert tree.findtext('.//subnet4/valid_lifetime')=='7200'
    assert tree.findtext('.//subnet4/option_data/domain_name_servers')=='10.100.0.1,10.100.0.2'
    csvdomain='mac,ipaddr,hostname,domain\n02:00:00:00:00:10,10.20.0.1,office,example.org'
    assert 'example.org' in migrate(csvdomain,None)['output']
    assert 'invalid reservation domain' in str(migrate(csvdomain.replace('example.org','x_'),None)['skipped'])
    policy="""<pfsense>
    <aliases><alias><name>block_feed</name><type>urltable</type><address>https://example.org/list.txt</address><updatefreq>2</updatefreq></alias>
      <alias><name>app_nodes</name><type>host</type><address>10.100.0.17</address></alias></aliases>
    <schedules><schedule><name>NewYear</name><timerange><month>12,1</month><day>31,1</day><hour>09:00-18:00</hour></timerange></schedule></schedules>
    <dnshaper><queue><name>guestlimit</name><number>10</number><bandwidth><item><bw>20</bw><bwscale>Mb</bwscale></item></bandwidth></queue></dnshaper>
    <filter>
      <rule><interface>lan</interface><type>pass</type><protocol>tcp</protocol><max-src-states>35</max-src-states>
      <statetype>sloppy state</statetype><statepolicy>if-bound</statepolicy><statetimeout>300</statetimeout>
      <tcpflags1>syn</tcpflags1><tcpflags2>syn,ack</tcpflags2><dnpipe>10</dnpipe><tag>WEB</tag>
      <source><network>lan</network></source><destination><address>app_nodes</address><port>443</port></destination></rule>
      <rule><interface>lan</interface><type>block</type><protocol>icmp</protocol><ipprotocol>inet6</ipprotocol>
      <icmptype>echoreq</icmptype><source><any/></source><destination><any/></destination></rule>
      <rule><interface>lan,wan</interface><floating>yes</floating><quick>yes</quick><direction>any</direction><sched>NewYear</sched>
      <type>block</type><source><any/></source><destination><any/></destination></rule>
    </filter>
    <nat><rule><interface>wan</interface><protocol>tcp/udp</protocol><source><any/></source>
    <destination><network>wanip</network><port>8443</port></destination><target>10.100.0.8</target>
    <local-port>443</local-port><natreflection>disable</natreflection><associated-rule-id>pass</associated-rule-id></rule></nat></pfsense>"""
    rules=migrate(policy,dual_target)
    assert not rules['skipped'],rules['skipped']
    table=ET.fromstring(rules['output'])
    assert table.findtext('.//alias/enabled')=='0' and table.findtext('.//alias/updatefreq')=='2'
    assert table.findtext('schedules/schedule/timerange/month')=='12,1'
    assert table.findtext('.//Filter/rules/rule/shaper1')==table.find('.//pipe').get('uuid')
    assert table.findtext('.//Filter/rules/rule/statetype')=='sloppy'
    assert table.findtext('.//Filter/rules/rule/state-policy')=='if-bound'
    assert table.findtext('.//Filter/rules/rule/tcpflags2')=='syn,ack'
    assert table.findtext('.//Filter/rules/rule[2]/icmp6type')=='128'
    assert table.findtext('.//Filter/rules/rule[3]/sched')=='NewYear'
    assert table.findtext('nat/rule/protocol')=='tcp/udp'
    assert table.findtext('nat/rule/pass')=='pass' and table.findtext('nat/rule/disabled')=='1'
    collision=rules['output'].replace('10.100.0.17','10.0.0.88')
    assert 'unknown address' in str(migrate(policy,collision)['skipped'])
    bad=migrate(policy.replace('list.txt','list.txt?token=SECRET'),dual_target)
    assert 'SECRET' not in str(bad)
    assert 'unresolved limiter' in str(migrate(policy.replace('<dnpipe>10','<dnpipe>99'),dual_target)['skipped'])
    services="""<pfsense>
      <virtualip>
        <vip><mode>carp</mode><subnet>192.168.1.100</subnet><subnet_bits>24</subnet_bits>
          <interface>lan</interface><vhid>32</vhid><advbase>1</advbase><advskew>100</advskew><password>SECRET</password></vip>
        <vip><mode>proxyarp</mode><subnet>192.168.1.105</subnet><subnet_bits>32</subnet_bits><interface>lan</interface></vip>
      </virtualip>
      <captiveportal><guest><interface>lan</interface><timeout>60</timeout><httpsname>portal.example.com</httpsname>
        <allowedip><dir>both</dir><ip>192.168.1.51</ip><sn>32</sn></allowedip>
        <passthrumac><mac>02:00:00:00:00:01</mac><action>pass</action></passthrumac>
        <passthrumac><mac>02:00:00:00:00:02</mac><action>block</action></passthrumac>
      </guest></captiveportal>
      <dhcrelay><interface>wan,lan</interface><server>192.0.2.4,192.0.2.5</server><agentoption/></dhcrelay>
    </pfsense>"""
    guarded=migrate(services,destination,network=True)
    assert 'SECRET' not in str(guarded)
    extra=migrate(services,destination,network=True,ha=True)
    assert not extra['skipped'], extra['skipped']
    ext=ET.fromstring(extra['output'])
    assert ext.findtext('virtualip/vip/vhid')=='32'
    assert ext.findtext('virtualip/vip/password')=='SECRET'
    assert ext.findtext('virtualip/vip[2]/mode')=='proxyarp'
    assert ext.findtext('.//zone/allowedMACAddresses')=='02:00:00:00:00:01'
    assert ext.findtext('.//zone/allowedAddresses')=='192.168.1.51/32'
    assert ext.findtext('.//zone/servername')=='portal.example.com'
    assert ext.findtext('.//DHCRelay/relays[2]/agent_info')=='1'
    assert ext.findtext('.//DHCRelay/destinations/server')=='192.0.2.4,192.0.2.5'
    with_plugins=advanced.replace('<password>SECRET</password></dyndns>', '<username>lab</username><password>U0VDUkVU</password><ttl>300</ttl><wildcard/></dyndns>')
    svc=migrate(with_plugins,destination,serviceSecrets=True)
    svc_root=ET.fromstring(svc['output'])
    assert svc_root.findtext('.//DynDNS/accounts/account/password')=='SECRET'
    assert svc_root.findtext('.//DynDNS/accounts/account/wildcard')=='1'
    assert svc_root.findtext('.//netsnmp/general/community')=='SECRET'
    assert 'SECRET' not in str({k:v for k,v in svc.items() if k!='output'})
    off=migrate(assigned.replace('<wireguard>', '<wireguard><config><enable>off</enable></config>'),wg_target,keys=True,activateWG=True)
    assert ET.fromstring(off['output']).findtext('.//servers/server/enabled')=='0'
    upload(0,assigned.encode())
    upload(1,wg_target.encode())
    page.locator('#options').evaluate('(e)=>e.open=true')
    page.check('#keys')
    page.check('#activateWG')
    page.click('#convert')
    page.wait_for_selector('#error:not(:empty)')
    assert 'do not match' in page.inner_text('#error')
    assert not page.locator('#result button.primary').count()
    mixed=migrate('mac,ipaddr,domain,=unrecognized\n02:00:00:00:00:01,10.0.0.25,,PRIVATE\ninvalid,10.0.0.26,,PRIVATE',None)
    assert mixed['audit'][0]=={'path':'CSV / mac','mapped':1,'review':1}
    assert mixed['audit'][-1]=={'path':'CSV / =unrecognized','mapped':0,'review':2}
    assert 'PRIVATE' not in str(mixed)
    annotated=migrate('<pfsense><other token="SECRET"><custom>SECRET</custom></other></pfsense>',None)
    assert '/other/@token × 1' in annotated['manual'] and 'SECRET' not in str(annotated)
    routed='''<pfsense>
    <system><dnsserver>192.0.2.53</dnsserver><dns1gw>Provider</dns1gw></system>
    <interfaces><wan><if>igb0</if><ipaddr>192.0.2.2</ipaddr><subnet>30</subnet><gateway>Provider</gateway></wan></interfaces>
    <gateways><gateway_item><name>Provider</name><interface>wan</interface><gateway>192.0.2.1</gateway></gateway_item></gateways>
    <ifgroups><ifgroupentry><ifname>PrivateNet</ifname><members>lan opt2</members></ifgroupentry></ifgroups>
    <filter><rule><interface>PrivateNet</interface><type>block</type><source><any/></source><destination><any/></destination></rule></filter>
    </pfsense>'''
    routed_base=dual_target.replace('</system>','<dnsserver>10.0.0.2</dnsserver></system><ifgroups version="1.0.0"/>')
    routes=migrate(routed,routed_base,network=True,identity=True)
    assert not routes['skipped'],routes['skipped']
    rt=ET.fromstring(routes['output'])
    assert rt.findtext('system/dns2gw')=='Provider' and rt.findtext('interfaces/wan/gateway')=='Provider'
    assert rt.findtext('ifgroups/ifgroupentry/members')=='lan,opt2'
    assert rt.findtext('.//Filter/rules/rule/interface')=='PrivateNet'
    assert 'missing or conflicting' in str(migrate(routed.replace('<name>Provider','<name>Another'),routed_base,network=True)['skipped'])
    primary=fresh.replace('<unboundplus version="1.0.16"/>','<unboundplus version="1.0.16"><general><enabled>1</enabled></general></unboundplus>')
    mirrors=migrate(home,primary,useUnbound=True,publishHosts=True)
    resolved=ET.fromstring(mirrors['output'])
    rr=resolved.findall('.//unboundplus/hosts/host')
    cn=resolved.findall('.//unboundplus/aliases/alias')
    assert len(rr)==len(cn)==4 and all(r.findtext('enabled')=='1' for r in rr+cn)
    assert {alias.findtext('host') for alias in cn}=={r.get('uuid') for r in rr}
    assert len(resolved.findall('dnsmasq/hosts'))==1
    assert 'Unbound answers on port 53' in str(migrate(home,primary)['added'])
    # A matching, ephemeral X25519 pair must also survive the browser download path.
    pair=page.evaluate('''async () => {
      const kp=await crypto.subtle.generateKey({name:'X25519'},true,['deriveBits']);
      const jwk=await crypto.subtle.exportKey('jwk', kp.privateKey);
      return [jwk.d,jwk.x].map(s=>s.replaceAll('-','+').replaceAll('_','/')+'=');
    }''')
    matching=assigned.replace(private,pair[0]).replace(public,pair[1])
    upload(0,matching.encode())
    for option in ['keys','activateWG','assignWG','wgRoutes']:
        page.check('#'+option)
    page.click('#convert')
    with page.expect_download() as event:
        page.click('#result button.primary')
    live=ET.parse(event.value.path())
    assert live.findtext('.//wireguard/general/enabled')=='1'
    assert live.findtext('.//servers/server/pubkey')==pair[1]
    assert pair[0] not in page.inner_text('#result')
    # The comparison in the app, the downloadable reference and the docs agree.
    coverage=page.evaluate('Object.entries(checklist)')
    with open('conversion-coverage.csv',newline='') as data:
        reference=[row for row in csv.reader(data) if row[0]=='pfSense XML']
    assert len(coverage)==len(reference)==42
    guide=Path('COVERAGE.md').read_text()
    for (key,description),row in zip(coverage,reference):
        assert row[4]==key and row[6]==description.split(' · ',1)[-1] and row[6] in guide, key
    from coverage_export import COLUMNS, comparison, markdown
    rows=comparison()
    assert len(rows)==107 and sum(r[3]=='Mapped' for r in rows)==64
    assert len({r[1] for r in rows if r[3]=='Mapped'})==10
    readme=Path('README.md').read_text(encoding='utf8')
    assert f'All {len(rows)} comparison entries' in readme and f'all {len(rows)} rows' in guide
    catchall=next(row[0] for row in rows if row[3]=='Unmapped')
    assert f'| 1–{catchall-1} |' in readme and f'| {catchall} | Other CSV' in readme
    assert f'| {catchall+1}–{catchall+26} |' in readme and f'| {catchall+27}–{len(rows)} |' in readme
    package_row=next(row[0] for row in rows if row[2]=='Package Manager')
    assert f'[row {package_row}]' in readme
    assert Path('exports/COMPARISON.md').read_text(encoding='utf8')==markdown(rows)
    with open('exports/Portshift-comparison.csv',encoding='utf-8-sig',newline='') as report:
        assert list(csv.reader(report))==[COLUMNS,*[[str(cell) for cell in row] for row in rows]]
    # Offline use should not require a server or a network request.
    offline=browser.new_page(viewport={'width':360,'height':800})
    requests=[]
    offline.on('request',lambda r: requests.append(r.url) if r.url.startswith(('https:', 'http:')) else None)
    offline.set_content(Path('index.html').read_text())
    offline.click('#sample')
    offline.click('#convert')
    offline.wait_for_selector('#result button.primary')
    offline.click('#options summary')
    assert offline.evaluate('document.documentElement.scrollWidth <= innerWidth')
    assert not requests
    offline.close()
    from extended_checks import run_extended
    from service_checks import check_services
    from migration_checks import check_migrations
    extended = run_extended(migrate) + check_services(migrate) + check_migrations(migrate)
    from csv_checks import check_reference
    extended.append(check_reference(migrate))
    # Exercise CSV layout recognition and repeated XML merges via the actual file controls.
    from extended_checks import TABLES
    page.reload()
    upload(1,extended[1].encode())
    page.click('#options summary')
    page.check('#kea4')
    page.locator('input[type=file]').first.set_input_files(
        dict(name='v6.csv',mimeType='text/csv',buffer=TABLES[1][0].encode()))
    page.click('#convert')
    with page.expect_download() as event:
        page.click('#result button.primary')
    assert event.value.suggested_filename=='opnsense-merged.xml'
    assert ET.parse(event.value.path()).findtext(".//reservation[hostname='back']/ip_address")=='2001:db8:5::23'
    for header in ('host,hostname,domain,ip', 'host,domain,ip,network,gateway'):
        page.locator('input[type=file]').first.set_input_files(
            dict(name='ambiguous.csv',mimeType='text/csv',buffer=(header+'\na,b,c,d').encode()))
        page.click('#convert')
        page.wait_for_selector('#error:not(:empty)')
        assert 'Ambiguous CSV' in page.inner_text('#error')
        assert not page.locator('#result button.primary').count()
    if os.environ.get('OPNSENSE_MODELS'):
        from model_check import check_models
        check_models(os.environ['OPNSENSE_MODELS'], [
            *extended, hop_result['output'], original_merge, merged['output'], migrated['output'], secure['output'], dual['output'],home_kea['output'],home_dns['output'],rules['output'],extra['output'],svc['output'],routes['output']
        ])
    server.shutdown()
    browser.close()
    print('Browser checks passed')
