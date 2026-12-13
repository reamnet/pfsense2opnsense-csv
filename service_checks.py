"""Synthetic pfSense service configurations and assertions on merged OPNsense XML."""
from xml.etree import ElementTree as ET
from extended_checks import BASE

LEASES = """<pfsense>
<interfaces><lan><if>igb0</if><ipaddr>10.83.0.1</ipaddr><subnet>24</subnet></lan></interfaces>
<dhcpd><lan><enable/><range><from>10.83.0.100</from><to>10.83.0.150</to></range>
<defaultleasetime>180</defaultleasetime><domain>lab.test</domain><dnsserver>10.83.0.1</dnsserver>
<domainsearchlist>lab.test; branch.test</domainsearchlist>
<netboot/><nextserver>10.83.0.3</nextserver><filename>boot/lab.efi</filename>
<staticmap><mac>52:54:00:bb:00:02</mac><ipaddr>10.83.0.25</ipaddr><hostname>desktop</hostname>
<domain>office.test</domain><domainsearchlist>office.test lab.test</domainsearchlist>
<gateway>10.83.0.1</gateway><ntpserver>10.83.0.1</ntpserver>
<dnsserver>10.83.0.1</dnsserver><dnsserver>10.83.0.2</dnsserver>
<netboot/><nextserver>10.83.0.4</nextserver><filename>boot/office.efi</filename></staticmap>
<staticmap><cid>01:52:54:00:aa:cc:dd</cid><ipaddr>10.83.0.26</ipaddr><hostname>phone</hostname></staticmap>
</lan></dhcpd>
<unbound><hosts><host>printer</host><domain>office.test</domain><ip>10.83.0.12</ip></hosts></unbound>
</pfsense>"""


def check_leases(migrate):
    opts = dict(network=True,kea4=True,newKea=True)
    result = migrate(LEASES,BASE,**opts)
    assert not result['skipped'],result['skipped']
    root = ET.fromstring(result['output'])
    assert root.findtext('.//subnet4/next_server')=='10.83.0.3'
    assert root.findtext('.//subnet4/option_data/domain_search')=='lab.test,branch.test'
    desk,phone = root.findall('.//dhcp4/reservations/reservation')
    assert desk.findtext('next_server')=='10.83.0.4'
    assert desk.findtext('option_data/boot_file_name')=='boot/office.efi'
    assert desk.findtext('option_data/domain_search')=='office.test,lab.test'
    assert desk.findtext('option_data/domain_name_servers')=='10.83.0.1,10.83.0.2'
    assert desk.findtext('option_data/routers')=='10.83.0.1'
    assert desk.findtext('option_data/ntp_servers')=='10.83.0.1'
    assert phone.findtext('client_id')=='01:52:54:00:aa:cc:dd' and phone.find('hw_address') is None
    for before,after in [('01:52:54:00:aa:cc:dd','plain'),('10.83.0.2</dnsserver>','bad</dnsserver>'),
                         ('office.test lab.test','invalid_'),('<netboot/>',''),('10.83.0.4</nextserver>','bad</nextserver>')]:
        assert migrate(LEASES.replace(before,after),BASE,**opts)['skipped'],before
    return result['output']


def check_services(migrate):
    check_ppp(migrate)  # Legacy PPP profiles do not have an MVC model.
    return [check_leases(migrate),check_resolver(migrate),check_policy(migrate),check_vpn(migrate),check_forward(migrate),check_numbered(migrate),check_trust(migrate)]

RESOLVER = """<pfsense><unbound><enable/><dnssec/><regdhcpstatic/><hideidentity/><hideversion/>
<prefetch/><prefetchkey/><dnssecstripped/><aggressivensec/><qname-minimisation-strict/>
<system_domain_local_zone_type>transparent</system_domain_local_zone_type>
<outgoing_num_tcp>12</outgoing_num_tcp><incoming_num_tcp>14</incoming_num_tcp>
<num_queries_per_thread>512</num_queries_per_thread><jostle_timeout>200</jostle_timeout>
<cache_max_ttl>3600</cache_max_ttl><cache_min_ttl>20</cache_min_ttl>
<infra_host_ttl>800</infra_host_ttl><infra_cache_numhosts>8000</infra_cache_numhosts>
<unwanted_reply_threshold>100000</unwanted_reply_threshold><log_verbosity>1</log_verbosity>
<infra_keep_probing>enabled</infra_keep_probing>
<hosts><host>office</host><domain>lab.test</domain><ip>10.83.0.2</ip></hosts>
</unbound></pfsense>"""


def check_resolver(migrate):
    locked = migrate(RESOLVER,BASE)
    assert ET.fromstring(locked['output']).find('.//general/dnssec') is None
    opts = dict(resolverSettings=True)
    result = migrate(RESOLVER,BASE,**opts)
    assert not result['skipped'],result['skipped']
    root = ET.fromstring(result['output'])
    assert root.findtext('.//general/dnssec')=='1'
    assert root.findtext('.//general/regdhcpstatic')=='1'
    assert root.findtext('.//advanced/qnameminstrict')=='1'
    assert root.findtext('.//advanced/cachemaxttl')=='3600'
    assert root.findtext('.//advanced/infrakeepprobing')=='1'
    for before,after in [('>20<','>7200<'),('>8000<','>100000000<'),('<enable/>','')]:
        bad = migrate(RESOLVER.replace(before,after),BASE,**opts)
        assert bad['skipped'] and ET.fromstring(bad['output']).find('.//general/dnssec') is None
    return result['output']

POLICY = """<pfsense><filter>
<rule><type>block</type><interface>lan</interface><protocol>icmp</protocol><ipprotocol>inet</ipprotocol>
<source><address>10.83.0.25</address></source><destination><network>lanip</network></destination>
<icmptype>echoreq</icmptype><log/><descr>Lab echo check</descr></rule>
<rule><type>pass</type><interface>lan</interface><protocol>udp</protocol><ipprotocol>inet</ipprotocol>
<source><network>lan</network></source><destination><any/><port>5060</port></destination>
<disablereplyto/><nopfsync/><dscp>EF</dscp><vlanprio>bk</vlanprio><vlanprioset>vo</vlanprioset>
<descr>Telephony test</descr></rule></filter></pfsense>"""


def check_policy(migrate):
    result = migrate(POLICY,BASE)
    assert not result['skipped'],result['skipped']
    first,second=ET.fromstring(result['output']).findall('.//Filter/rules/rule')
    assert first.findtext('enabled')=='0' and first.findtext('action')=='block'
    assert second.findtext('tos')=='ef' and second.findtext('prio')=='0'
    assert second.findtext('set-prio')=='5' and second.findtext('nopfsync')=='1'
    assert second.findtext('disablereplyto')=='1'
    for before,after in [('>EF<','>af45<'),('>vo<','>8<'),('>bk<','>other<')]:
        bad=migrate(POLICY.replace(before,after),BASE)
        assert len(bad['skipped'])==1
        assert len(ET.fromstring(bad['output']).findall('.//Filter/rules/rule'))==1
    return result['output']

PPP = """<pfsense><interfaces><wan><enable/><if>pppoe0</if><ipaddr>pppoe</ipaddr></wan></interfaces>
<ppps><ppp><ptpid>0</ptpid><type>pppoe</type><if>pppoe0</if><ports>igb0</ports>
<username>synthetic-user@lab.test</username><password>U1lOVEhFVElDLU9OTFk=</password>
<provider>LabNetwork</provider><mtu>1492</mtu><mru>1492</mru><tcpmssfix/><descr>Lab uplink</descr></ppp></ppps></pfsense>"""


def check_ppp(migrate):
    base=BASE.replace('<wan><if>','<wan><enable>1</enable><if>')
    opts=dict(network=True,pppoe=True)
    for flags in [{},{'network':True,'credentials':True},{'pppoe':True}]:
        locked=migrate(PPP,base,**flags)
        assert locked['skipped'] and 'synthetic-user' not in str(locked) and 'U1lOVEh' not in str(locked)
    result=migrate(PPP,base,**opts)
    assert not result['skipped'],result['skipped']
    root=ET.fromstring(result['output'])
    assert root.findtext('interfaces/wan/if')=='pppoe0'
    assert root.findtext('interfaces/wan/ipaddr')=='pppoe'
    assert root.findtext('ppps/ppp/ports')=='em0'
    assert root.findtext('ppps/ppp/password')=='U1lOVEhFVElDLU9OTFk='
    metadata=str({k:v for k,v in result.items() if k!='output'})
    assert 'U1lOVEh' not in metadata and 'synthetic-user' not in metadata
    for src,tgt in [(PPP.replace('igb0','igb0,igb1'),base),(PPP.replace('igb0','igb0.10'),base),
                    (PPP.replace('synthetic-user','broken&#10;name'),base),(PPP.replace('1492','1600'),base),
                    (PPP.replace('U1lOVEhFVElDLU9OTFk=','YQpi'),base),(PPP,base.replace('>dhcp<','>192.0.2.1<')),
                    (PPP,base.replace('<nat/>','<nat/><ppps><ppp><ptpid>0</ptpid></ppp></ppps>'))]:
        bad=migrate(src,tgt,**opts)
        assert bad['skipped'] and ET.fromstring(bad['output']).findtext('interfaces/wan/if')=='em0'
        assert 'synthetic-user' not in str(bad) and 'U1lOVEh' not in str(bad)

VPN = """<pfsense><ca><refid>64cafe1234567</refid><crt>CA_SAMPLE</crt></ca>
<cert><refid>64cafe1234568</refid><caref>64cafe1234567</caref><crt>CERT_SAMPLE</crt></cert>
<openvpn><openvpn-server><vpnid>7</vpnid><caref>64cafe1234567</caref><certref>64cafe1234568</certref>
<topology>subnet</topology><tunnel_network>10.7.0.0/24</tunnel_network><local_port>1194</local_port>
<gwredir>yes</gwredir><gwredir6>yes</gwredir6></openvpn-server>
<openvpn-csc><common_name>office1</common_name><block/><description>Office access</description>
<server_list>7</server_list><tunnel_network>10.7.0.22/24</tunnel_network>
<local_network>10.0.1.0/24</local_network><local_networkv6>2001:db8:1::/64</local_networkv6>
<remote_network>10.0.2.0/24</remote_network><gateway>10.7.0.1</gateway>
<dns_server1>10.7.0.1</dns_server1><dns_domain>office.test</dns_domain>
<ntp_server1>10.0.1.8</ntp_server1><wins_server1>10.0.1.9</wins_server1><push_reset/>
</openvpn-csc><openvpn-csc><common_name>blocked</common_name><block>yes</block></openvpn-csc>
</openvpn><ipsec><phase1><ikeid>2</ikeid><iketype>ikev2</iketype><remote-gateway>192.0.2.6</remote-gateway>
<mobike>off</mobike><nat_traversal>force</nat_traversal><dpd_delay>15</dpd_delay><dpd_maxfail>4</dpd_maxfail>
<startaction>trap</startaction><closeaction>start</closeaction></phase1>
<phase2><ikeid>2</ikeid><mode>tunnel</mode><localid><type>network</type><address>10.1.0.0</address><netbits>16</netbits></localid>
<remoteid><type>network</type><address>10.2.0.0</address><netbits>16</netbits></remoteid></phase2>
<phase1><ikeid>1</ikeid><iketype>ikev1</iketype><remote-gateway>192.0.2.7</remote-gateway>
<nat_traversal>on</nat_traversal><dpd_delay>15</dpd_delay><dpd_maxfail>4</dpd_maxfail></phase1></ipsec></pfsense>"""


def check_vpn(migrate):
    from base64 import b64encode
    def certificate(payload):
        return b64encode(f'-----BEGIN CERTIFICATE-----\n{payload}\n-----END CERTIFICATE-----'.encode()).decode()
    source = VPN.replace('CA_SAMPLE',certificate('QUJD')).replace('CERT_SAMPLE',certificate('QkNE'))
    base = BASE.replace('</OPNsense>','<OpenVPN version="1.0.1"/><Swanctl version="1.0.0"/></OPNsense>')
    result = migrate(source,base,trust=True)
    assert not result['skipped'],result['skipped']
    tree = ET.fromstring(result['output'])
    server=tree.find('.//Instance')
    assert server.findtext('redirect_gateway')=='def1,ipv6'
    roaming = source.replace('<vpnid>7', """<mode>server_tls_user</mode><authmode>Local Database</authmode><cert_depth>3</cert_depth>
        <dynamic_ip>yes</dynamic_ip><passtos>yes</passtos><strictusercn>yes</strictusercn>
        <username_as_common_name>enabled</username_as_common_name><vpnid>7""")
    def imported(doc):
        return ET.fromstring(migrate(doc,base,trust=True)['output']).find('.//Instance')
    staged_result=migrate(roaming,base,trust=True)
    assert not staged_result['skipped'],staged_result['skipped']
    staged=ET.fromstring(staged_result['output']).find('.//Instance')
    assert staged.findtext('enabled')=='0' and staged.findtext('cert_depth')=='3'
    assert staged.findtext('various_flags')=='passtos,persist-remote-ip,float'
    assert staged.findtext('authmode')=='Local Database' and staged.findtext('verify_client_cert')=='require'
    for backend in ('','RADIUS','Local Database,LDAP'):
        assert imported(roaming.replace('Local Database',backend)) is None
    password=imported(roaming.replace('server_tls_user','server_user'))
    assert password.findtext('authmode')=='Local Database' and password.findtext('verify_client_cert')=='none'
    assert password.find('strictusercn') is None and password.findtext('enabled')=='0'
    assert staged.findtext('strictusercn')=='1' and staged.findtext('username_as_common_name')=='1'
    assert imported(roaming.replace('>3</cert_depth>','>6</cert_depth>')) is None
    assert imported(roaming.replace('<cert_depth>3</cert_depth>','')).findtext('cert_depth')=='1'
    explicit=imported(roaming.replace('<cert_depth>3</cert_depth>','<cert_depth/>'))
    assert explicit.find('cert_depth') is None
    plain=imported(roaming.replace('server_tls_user','server_tls').replace('>yes<','>no<'))
    assert all(plain.find(k) is None for k in ('strictusercn','username_as_common_name','various_flags'))
    client=source.replace('</openvpn>',"""<openvpn-client><caref>64cafe1234567</caref>
        <server_addr>vpn.example.org</server_addr><route_no_pull>yes</route_no_pull>
        <dynamic_ip>on</dynamic_ip><passtos>off</passtos></openvpn-client></openvpn>""")
    assert imported(client).findtext('various_flags')=='route-nopull,persist-remote-ip,float'
    first,second=tree.findall('.//Overwrite')
    assert all(o.findtext('servers')==server.get('uuid') and o.findtext('enabled')=='0' for o in (first,second))
    assert first.findtext('local_networks')=='10.0.1.0/24,2001:db8:1::/64'
    assert first.findtext('wins_servers')=='10.0.1.9'
    assert first.findtext('block')=='0' and first.findtext('push_reset')=='1'
    assert second.findtext('block')=='1'
    assert tree.findtext('.//Connection/mobike')=='0'
    assert tree.findtext('.//Connection/encap')=='1'
    assert tree.find('.//Connection').find('dpd_timeout') is None
    assert tree.findtext('.//Connection[2]/dpd_timeout')=='75'
    assert tree.findtext('.//child/dpd_action')=='start'
    locked=migrate(source,base)
    assert ET.fromstring(locked['output']).find('.//Overwrite') is None
    for old,new in [('>7</server_list>','>99</server_list>'),('office1','DEFAULT'),('10.0.2.0/24','10.0.2.0/44')]:
        bad=migrate(source.replace(old,new),base,trust=True)
        assert len(ET.fromstring(bad['output']).findall('.//Overwrite'))==1
    return staged_result['output']

FORWARD = """<pfsense><interfaces><wan><if>igb0</if><ipaddr>192.0.2.1</ipaddr><subnet>24</subnet></wan></interfaces>
<unbound><hosts><host>forward</host><domain>lab.test</domain><ip>192.0.2.99</ip></hosts>
<acls><aclname>LabProbe</aclname><aclaction>allow</aclaction><row><acl_network>192.0.2.2</acl_network><mask>32</mask></row></acls></unbound>
<nat><rule><interface>wan</interface><ipprotocol>inet</ipprotocol><protocol>udp</protocol>
<source><address>192.0.2.2</address></source><destination><network>wanip</network><port>1053</port></destination>
<target>192.168.1.1</target><local-port>53</local-port><descr>Lab DNS</descr><associated-rule-id>linkDNS</associated-rule-id></rule></nat>
<filter><rule><type>pass</type><interface>wan</interface><ipprotocol>inet</ipprotocol><protocol>udp</protocol>
<source><address>192.0.2.2</address></source><destination><address>192.168.1.1</address><port>53</port></destination>
<associated-rule-id>linkDNS</associated-rule-id></rule>
<rule><type>pass</type><interface>wan</interface><protocol>icmp</protocol><ipprotocol>inet</ipprotocol>
<source><address>192.0.2.2</address></source><destination><network>wanip</network></destination>
<icmptype>echoreq</icmptype><nopfsync/><disablereplyto/><descr>Lab echo</descr></rule></filter></pfsense>"""


def check_forward(migrate):
    result = migrate(FORWARD,BASE,network=True)
    assert not result['skipped'],result['skipped']
    root=ET.fromstring(result['output'])
    assert root.findtext('nat/rule/pass')=='rule' and root.findtext('nat/rule/disabled')=='1'
    assert root.findtext('nat/rule/destination/port')=='1053'
    assert root.findtext('nat/rule/local-port')=='53'
    rules=root.findall('.//Filter/rules/rule')
    assert len(rules)==1 and rules[0].findtext('enabled')=='0'
    assert rules[0].findtext('source_net')=='192.0.2.2'
    return result['output']

def option(code,kind,value):
    from base64 import b64encode
    encoded=b64encode(value.encode()).decode()
    return f'<item><number>{code}</number><type>{kind}</type><value>{encoded}</value></item>'


OPTIONS = LEASES.replace('<staticmap><mac>', '<numberoptions>'+
    option(2,'signed integer 32','-3600')+option(26,'unsigned integer 16','1492')+
    option(44,'ip-address','10.83.0.6')+option(46,'unsigned integer 8','8')+
    option(43,'string','01:04:0a:53:00:08')+option(39,'boolean','off')+
    option(224,'text','office-secret')+'</numberoptions><staticmap><mac>').replace(
    '</filename></staticmap>','</filename><numberoptions>'+
    option(44,'ip-address','10.83.0.8')+option(225,'string','"device"')+'</numberoptions></staticmap>')


def check_numbered(migrate):
    params=dict(network=True,newKea=True,kea4=True)
    assert ET.fromstring(migrate(OPTIONS,BASE,**params)['output']).find('.//dhcp4/options/option') is None
    params['customDhcp']=True
    result=migrate(OPTIONS,BASE,**params)
    assert not result['skipped'],result['skipped']
    assert 'office-secret' not in str(result)
    tree=ET.fromstring(result['output'])
    rows={item.get('uuid'):item for item in tree.findall('.//dhcp4/options/option')}
    def linked(path):
        refs=tree.findtext(path+'/option').split(',')
        assert all(rows[r].findtext('encoding')=='hex' and rows[r].findtext('force')=='0' for r in refs)
        return {rows[r].findtext('code'):rows[r].findtext('data') for r in refs}
    assert linked('.//subnet4')==dict(zip(['2','26','44','46','43','39','224'],
        ['fffff1f0','05d4','0a530006','08','01040a530008','00',b'office-secret'.hex()]))
    assert linked('.//dhcp4/reservations/reservation')=={'44':'0a530008','225':b'device'.hex()}
    assert len(rows)==9
    for bad in [option(46,'unsigned integer 8','1'),option(3,'ip-address','10.0.0.1'),
                option(227,'signed integer 8','-129'),option(227,'unsigned integer 32','4294967296'),
                option(227,'string','malformed'), option(227,'text','a'*256),option(227,'ip-address','missing.test'),
                option(227,'text','x').replace('eA==','!!')]:
        case=migrate(OPTIONS.replace('<numberoptions>','<numberoptions>'+bad,1),BASE,**params)
        assert case['skipped'] and len(ET.fromstring(case['output']).findall('.//dhcp4/options/option'))<=9
    assert migrate(OPTIONS,BASE.replace('<dhcp4 version="1.0.8"/>','<dhcp4 version="1.0.8"><general><enabled>1</enabled></general></dhcp4>'),**params)['skipped']
    return result['output']

def check_trust(migrate):
    from base64 import b64encode
    def pem(kind,payload):
        return b64encode(f'-----BEGIN {kind}-----\n{payload}\n-----END {kind}-----'.encode()).decode()
    base=BASE.replace('</OPNsense>','<OpenVPN version="1.0.1"/><Swanctl version="1.0.0"/></OPNsense>')
    issuer='64cafe1234567'
    parent='64cafe1234569'
    listid='64cafe123456a'
    ca=f'<ca><refid>{parent}</refid><crt>{pem("CERTIFICATE","REVF")}</crt></ca>'
    crl=f'<crl><refid>{listid}</refid><caref>{issuer}</caref><text>{pem("X509 CRL","QUJD")}</text></crl>'
    src=VPN.replace('CA_SAMPLE',pem('CERTIFICATE','QUJD')).replace('CERT_SAMPLE',pem('CERTIFICATE','RkdI'))
    src=src.replace('</ca>',f'<caref>{parent}</caref></ca>'+crl+ca).replace('<vpnid>7',f'<crlref>{listid}</crlref><vpnid>7')
    result=migrate(src,base,trust=True)
    assert not result['skipped'],result['skipped']
    tree=ET.fromstring(result['output'])
    assert [n.findtext('refid') for n in tree.findall('ca')]==[parent,issuer]
    assert tree.findtext('crl/crlmethod')=='existing'
    assert tree.findtext('.//Instance/crl')==listid
    assert tree.findtext('.//Instance/enabled')=='0'
    for bad in [src.replace(crl,''),src.replace(crl,crl*2),src.replace(crl,crl.replace(issuer,parent)),
                src.replace(crl,crl.replace(pem('X509 CRL','QUJD'),'bad')),
                src.replace(ca,ca.replace('</ca>',f'<caref>{issuer}</caref></ca>')),src.replace(ca,ca*2)]:
        negative=migrate(bad,base,trust=True)
        assert negative['skipped'] and ET.fromstring(negative['output']).find('.//Instance') is None
    assert ET.fromstring(migrate(src,base)['output']).find('crl') is None
    # CRLs are legacy controller records outside the MVC model files.
    tree.remove(tree.find('crl'))
    return ET.tostring(tree,encoding='unicode')
