# Portshift

A standalone, browser-based migration helper for pfSense → OPNsense. **Partial migration only.** No backend, analytics, remote assets, or browser storage. Download `index.html` from a trusted copy of this repository and open it in a modern browser. Try the sample data before using real files. For shared access, serve just `index.html` over HTTPS on a static host such as GitHub Pages. Never add backups to the repository or web directory.

[Download the offline ZIP](https://github.com/reamnet/pfsense2opnsense-csv/raw/refs/heads/main/exports/Portshift.zip) · [All 107 comparison entries](exports/COMPARISON.md) · [Excel workbook](exports/Portshift-comparison.xlsx) · [Comparison CSV](exports/Portshift-comparison.csv)

## What transfers

| Reference rows | What they cover | Current result |
|---|---|---|
| 1–64 | Ten CSV layouts | The browser tests exercise every listed field and its alternative header spellings. Some fields control whether a record is imported. |
| 65 | Other CSV columns | The app reports the column and review count. Its values stay out of the output. |
| 66–91 | The 26 pfSense XML backup menu areas | 24 have partial mappings. Vouchers and historical graphs produce separate downloads. |
| 92–107 | Additional XML sections | 16 have partial mappings, including gateways, trust material, bridges and relays. |

To see what transfers **from your own backup**, extract the ZIP and open `Portshift/index.html`. Select the source file and, for a merged restore, a fresh OPNsense XML backup. Select **Review conversion**, then **Download field comparison CSV**. The comparison shows how many occurrences of each field were mapped and how many need review. A skipped record can leave several fields for review. Check the skipped-record reasons alongside the counts.

A successful conversion does not certify that the destination has the same behavior. For example, WireGuard is covered by [row 81](exports/COMPARISON.md#xml-section-comparison) under Package Manager. It needs the package data in the source XML and compatible WireGuard models in the destination. Check [WireGuard setup](#wireguard) before enabling it.

## Migrating a router

Portshift has partial XML mappings in 24 of the 26 pfSense backup menu areas. The other two produce a voucher reissue plan and RRDtool graph exports. There are also mappings for sixteen additional XML sections. Read [the coverage table](COVERAGE.md), [CSV comparison](conversion-coverage.csv) and [OPNsense lab results](LAB-VALIDATION.md) before switching routers.

1. Export **All** as unencrypted XML from pfSense under Diagnostics → Backup & Restore. Include package data if you want WireGuard records and package suggestions. Include RRD data only if you need historical graphs. Each file must be UTF-8 and at most 20 MiB.
2. Prepare an isolated target on the intended OPNsense version. Assign matching WAN, LAN and OPT numbers, install the relevant plugins and initialize target services. Export a fresh, full, unencrypted backup from System → Configuration → Backups. Save an untouched copy for rollback.
3. Choose both files. Under **Migration options**, select only the changes you want. Review these again if you replace a file. With just the source XML, you can inventory it, export eligible Dnsmasq reservations and retrieve available voucher plans and graphs.
4. Select **Review conversion**. Compare the proposed records and skipped items with the originals. Download the field comparison CSV and migration report. Check unresolved paths even if every record was added. Names, descriptions and addresses can be sensitive. Field counts describe use by the converter. They cannot establish that the routers behave identically.
5. Test the merged XML via Backups on an isolated system with console access and rollback available. Confirm logins and management access first. Rebuild missing service configuration, check every interface, gateway, alias, DHCP scope and DNS response, and verify both allowed and denied traffic before cutover. Verify VPN identity, certificates and routing separately.

### What can change on restore

- **Existing policies remain active**, including broad default allow rules. New firewall rules, NAT, routes, gateways, OpenVPN and IPsec profiles, Unbound forwards, relays, shapers, portals, Dynamic DNS, syslog destinations and scheduled actions start disabled. Reconcile the active destination policy with the source before connecting a WAN. A disabled block rule provides no protection.
- **Interfaces and addressing** can disconnect you. The tool matches WAN, LAN and OPT identifiers. Match physical roles first. A static address can reference a migrated gateway that still needs activation. Check the default route, reachability and monitor targets. Supply spare port mappings like `igb2=igc2, igb3=igc3` only for verified unused ports. Review VLAN trunks, link aggregation and bridges. CARP can compete with a live router. Enable that migration option only on an isolated network.
- **DHCP and DNS** changes can affect existing services. Dnsmasq is the default IPv4 destination. Pool replacement requires a separate selection and only handles one plain IPv4 range on that interface. Changing an address without migrating its pool may leave the old range outside the subnet. Check all ranges and options. Kea can use matching subnets or create new ones for static assignments on a disabled service. Check bindings, DNS, router advertisements and options. Ensure only the intended DHCP service answers on each segment.
- **DNS overrides** require a resolver that clients can reach. The 26.7 lab image ran Unbound on port 53 and Dnsmasq on 53053. Select Unbound for source Dnsmasq host overrides if appropriate. Unbound hosts and aliases start disabled unless you select publication on an already enabled resolver. Verify both IPv4 and IPv6 with client queries.
- **Secrets and access** require careful handling. Local accounts are disabled and receive new IDs. Review groups, reset passwords and assign privileges separately. Verify certificate fingerprints, key pairs, trust and expiry. CA signing keys are excluded. The key option can copy WireGuard, OpenVPN TLS and end-entity certificate private material. Other options can copy OpenVPN logins, IPsec secrets, Dynamic DNS credentials, SNMP communities and CARP passwords. A disabled record can still contain a secret. Existing destination secrets are retained. Keep every restore and report private.

### WAN and service settings

- **PPPoE can dial on restore.** Select network changes and PPPoE replacement together only for an enabled single-port source and a plain DHCP target WAN. This copies reversible credentials to the XML. Verify the physical port, provider, MTU, MRU, IPv6 and routes before connecting the uplink. For a single 802.1Q ISP tag on a dedicated port, also select tagged PPPoE. Check the VLAN ID and priority. This creates the VLAN and PPPoE profile together. Configure shared trunks and advanced sessions manually.
- **Kea DHCPv4** uses a MAC where available or a colon-separated hexadecimal client ID. With network changes, check reservation-specific DNS, domain, search list, gateway, NTP and boot settings against the subnet defaults. The separate numbered-option switch is for disabled Kea services. Check [supported codes](COVERAGE.md#dhcpv4-option-reference), vendor data and sensitive values before enabling. Test a renewal from each type of client.
- **Split new Kea pools** requires network changes and an empty destination pool. Select Kea for IPv4. For IPv4 and IPv6 address ranges, the app excludes source static mappings, existing Kea reservation addresses and individual IP aliases or CARP addresses on the same interface. It skips any range that would leave zero or more than 256 pieces. Review excluded addresses even when the reservation itself needs manual repair. Delegated prefixes are handled separately.
- **Restricted pools need manual setup.** The converter skips pools with deny-unknown, static ARP or MAC allow/deny restrictions. An existing target range may still issue leases. Check it before connecting clients. For a disabled Kea DHCPv4 service with no conflicting policy or client-ID reservations, the app can transfer the source setting to ignore client IDs for lease matching. Supply a MAC for each affected reservation.
- **Unbound settings** can change DNS validation, hardening, registration and cache behavior independently of host publication. Review port, bindings, DNSSEC trust anchors and forwarding separately. Test local and public names, including validation failures, before cutover.
- **VPNs and trust** require a separate activation review. Check every OpenVPN server and client override together, including block rules and pushed routes. Recreate default overrides manually. Missing or mismatched required revocation lists cause the VPN profile to be skipped. Imported lists are static snapshots. The app checks PEM formatting and references only. Verify signatures, issuer, validity dates and revocations independently, then arrange updates before enabling a VPN. Review IPsec peer detection timers and actions with the other endpoint.

### Static ARP and DNS bindings

- **Static ARP** installs permanent IP-to-MAC mappings at restore. Select network changes and static ARP only for known devices. The app checks that a reservation was imported, that the address is on exactly one active internal subnet and that no known neighbor, gateway or virtual IP conflicts. A replacement network card or randomized MAC can break connectivity. A per-host pin cannot enforce the source network's global static ARP policy.
- **Unbound listeners** require network changes and an explicit source list containing loopback plus at least one mapped LAN or OPT interface. OPNsense adds loopback automatically. The converter keeps custom destination lists and leaves WAN listeners, strict outgoing mode and wildcard selections for manual review. Verify access from each client network and review interface ACLs.
- **Unbound server directives** can translate one base64-encoded custom `server:` block into [native settings](https://github.com/opnsense/core/blob/26.7/src/opnsense/service/templates/OPNsense/Unbound/core/advanced.conf). The supported options control expired answers, negative TTL, discard timeouts, extended statistics and enabling NXDOMAIN hardening. Unknown directives, duplicate keys, includes and invalid values skip the whole custom block. The regular resolver option also maps the pfSense checkbox for serving expired records. Verify the balance between stale answers and availability.
- **Unbound memory** is opt-in. The pfSense message cache size is in MiB and its RRset cache is twice that size. For example, 10 becomes `10m` and `20m`. Check available memory before using the larger values. Existing custom sizes are preserved.
- **Dnsmasq forwarding** requires network changes, matching internal interfaces and a matching DNS port. It preserves the destination's enablement and adds selected flags for upstream order, local names, reverse lookups, static and dynamic registration, DHCP precedence and strict binding. Check DNS and DHCP together, especially when Unbound also runs on the router. Custom options and upstream-only configurations need manual review.

### Gateways and failover groups

The converter stages new gateways disabled. OPNsense requires enabled gateway members for groups. Choose one of these workflows.

1. Import the gateways, review them in isolation and enable the intended members. Export a fresh target backup. Run the conversion again using the group and rule sections. Existing members must match the source name, address and interface.
2. For a single import on an isolated target, select network changes and **Enable eligible directly connected static gateways**. This can change routing immediately on restore. The converter checks for a matching static subnet, enabled interfaces and a distinct on-link address. It leaves forced-down, dynamic, off-link and WireGuard gateways disabled. Review the report for skipped members and rules.

The separate upstream option marks a newly imported default gateway as a candidate only when no existing upstream for that family is present. Verify actual priority, connected routes, provider requirements and the router's chosen default after restoration. Use the WAN private and bogon blocking option only when the uplink should reject those sources. A management or provider network using private addresses could become unreachable.

pfSense probe, loss and averaging intervals are milliseconds. OPNsense dpinger takes integer seconds. If any interval requires rounding or the averaging period is too short, the converter leaves all three at target defaults for review and skips automatic gateway activation. Latency thresholds stay in milliseconds. Check the monitor host route and probe payload separately.

### Checking a revocation list

Export the public issuer certificate and the restored revocation list in PEM format from the isolated target. Compare the issuer certificate fingerprint with an independent trusted copy. With OpenSSL installed, run the following locally using those two files.

```sh
openssl x509 -in issuer.pem -noout -fingerprint -sha256
openssl crl -in restored.crl.pem -CAfile issuer.pem -verify -noout -issuer -lastupdate -nextupdate
openssl crl -in restored.crl.pem -noout -text
```

Check the verification result, validity window and expected revoked serial numbers. Test a known revoked client and a valid client in isolation. Assign responsibility for replacing the snapshot when the issuer publishes a new list. The converter leaves the CA signing key on the source.

### Firewall and traffic policies

Select **Stage disabled floating firewall rules for all interfaces** only after reviewing the target interfaces. A floating rule with an explicit `any` or empty interface field and a direction becomes an unbound rule, including any newly assigned interface. Missing interfaces and mixed lists such as `lan,any` are rejected. Single-interface floating rules need a priority review because [OPNsense groups rules by scope](https://github.com/opnsense/core/blob/26.7/src/opnsense/mvc/app/models/OPNsense/Firewall/FieldTypes/FilterRuleField.php).

The [pfSense filter generator](https://github.com/pfsense/pfsense/blob/master/src/etc/inc/filter.inc) uses one state timeout field. UDP rules now set `udp-multiple`. TCP and SCTP use `statetimeout`. TCP/UDP rules set both. A timeout for all protocols needs manual setup because the other protocol timeout has no matching field. An explicit default reflection choice inherits the target NAT policy. NAT plus proxy requires manual setup.

The optional **hybrid outbound NAT** switch keeps automatic translations and permits staged manual rules. It requires network changes, hybrid mode in the source and an automatic target with no existing outbound rules, including disabled ones. The converter preserves a different destination mode. Review automatic rules and any exclusions together before enabling translations.

For an explicit dual-stack outbound rule with interface addresses, check both disabled entries. A literal address can determine the family when the source omits it. With no explicit family or literal address, check whether an additional IPv6 rule is needed. Aligned static translation pools can transfer with the default algorithm. Rebuild custom pool algorithms, source hash keys and endpoint-independent NAT separately. Check rules referring to `(self)` against all addresses on the new firewall.


- Check the order of no-redirect exemptions and destination NAT rules. The converter keeps an exemption before later redirects from the same import. Two redirects may share an external port when their source or destination ranges cannot overlap. Ambiguous overlaps stay in the review list. Check any GRE, ESP or ICMP redirects and their separate firewall policy. Activate required exclusions first on an isolated target.

- To stage group rules, select VPN group import on a target that already has the corresponding service enabled. The WireGuard group covers all its tunnels. OpenVPN and IPsec need enabled instances or connections. Re-export the target after preparing those services. Review every affected tunnel before activating any rule.
- One-way floating match rules can become disabled IPFW traffic shaper classifiers when they name one converted limiter or queue. Use a single interface and direction with literal addresses and ports. For TCP and UDP, at least one literal address or network must establish the IP family. Check the pre- or post-NAT addresses, DSCP and order. These classifiers do not grant firewall access.
- Captive portal zones can select the local database and a multiple-session or last-login policy. Portal users, privileges and login pages require a separate review. Confirm the authentication backend and test who can connect before enabling the zone.

### Outbound NAT pool algorithms

**Requires OPNsense 26.7.4 or newer.** Confirm the pool selector is present under outbound NAT and select **I verified outbound NAT pool selection**. Otherwise the converter skips rules with explicit algorithms. The [26.7.3 filter](https://github.com/opnsense/core/blob/26.7.3/src/opnsense/mvc/app/models/OPNsense/Firewall/Filter.xml) shares a model version with 26.7.4 but lacks these settings. Earlier targets can silently omit the algorithm when generating rules. Use a fresh backup after upgrading.

Portshift stages subnet translations with round-robin, random, either of their sticky variants, bitmask or source-hash. Host aliases support only the two round-robin variants. The [pfSense editor](https://github.com/pfsense/pfsense/blob/master/src/usr/local/pfSense/include/www/firewall_nat_out.inc) stores explicit source-hash keys as 32 hexadecimal digits after `0x`. Select **Include explicit outbound NAT source-hash keys** to copy those values to the [OPNsense filter model](https://github.com/opnsense/core/blob/26.7.4/src/opnsense/mvc/app/models/OPNsense/Firewall/Filter.xml). Without that choice the converter skips the keyed rule. A missing source key can produce a different address selection on the new router. Rules start disabled. Check address ownership, pool distribution and return routing before cutover.

### High availability

**Unicast pfsync sends firewall state in cleartext and activates on restore.** Use this option only with two isolated, trusted OPNsense peers and a dedicated physical OPT link. Do not use the public WAN or a shared client network. Choose network changes and state synchronization together. Adding a CARP address requires its own separate option.

**Before cutover**, review the [failover test results](LAB-VALIDATION.md#failover-and-traffic-classification). Both lab routers recorded pfsync errors even though all sampled test states replicated. Verify established connections across failover on your equipment.

1. Export each node separately. Match the OPT role to a different dedicated port on each router. Assign unique static private IPv4 addresses on the same subnet. The peer address must be explicit. Multicast, dynamic assignments and an existing HA configuration need manual setup.
2. Check that both nodes use compatible pfsync versions. The converter retains the target version. Confirm the peer address on each node and allow only the intended peer on the synchronization link. Imported firewall rules start disabled.
3. Check CARP membership, VHID, priorities and shared addresses on the service networks. Verify the master and backup roles, state replication and recovery in both directions. Test a real client through the pair before cutover.
4. Configure XML-RPC synchronization separately after checking which router should control the configuration. Sync credentials and configuration targets stay out of the import.

### Alias feeds

The [pfSense alias editor](https://github.com/pfsense/pfsense/blob/master/src/usr/local/www/firewall_aliases_edit.php) stores URL tables under `url` and can store URL imports under `aliasurl`. Portshift uses a single explicit HTTPS source when present and supports the older `address` layout. Downloaded IP snapshots stay out of the URL field. Feeds start disabled. Verify the URL, refresh schedule and downloaded data before relying on a rule.

### pfBlockerNG IP lists

Select the IP list option to stage IPv4 or IPv6 custom addresses and aligned networks. Enabled Auto HTTPS feeds need a daily or weekly refresh. Combined sources become a disabled network group with separate disabled member aliases. The [package](https://github.com/pfsense/FreeBSD-ports/blob/devel/net/pfSense-pkg-pfBlockerNG/files/usr/local/pkg/pfblockerng/pfblockerng.inc) generates local URL table placeholders. These can appear as skipped aliases even when the named package list converts successfully.

Check each member, update schedule and remote file format. Recreate suppression, aggregation, GeoIP, automatic firewall actions and rule references. Disabled aliases alone do not filter traffic.

### pfBlockerNG DNSBL

Select the DNSBL option with an initialized Unbound backup. Portshift translates each eligible [pfSense Unbound group](https://github.com/pfsense/FreeBSD-ports/blob/devel/net/pfSense-pkg-pfBlockerNG/files/usr/local/www/pfblockerng/pfblockerng_category_edit.php) into a disabled [Unbound blocklist](https://github.com/opnsense/core/blob/26.7/src/opnsense/service/templates/OPNsense/Unbound/core/blocklists.conf). It reads plain domains from custom entries and copies enabled Auto feeds with simple HTTPS paths. The browser never retrieves the feeds. Paths may contain sensitive identifiers and are included in the restore.

Simple suppression domains become anchored exceptions. A leading dot includes subdomains. Check exceptions on **every** policy, especially existing policies. An unrecognized entry skips the group. Review network scope, feed format, refresh schedule, logging, sinkhole responses and wildcard behavior before enabling. Rebuild TLD, SafeSearch, regex and other package-specific policies manually. After enabling a reviewed policy on a lab router, update the blocklists and test both blocked names and exceptions. Restart Unbound if changes have not loaded. The first query on the isolated 26.7 test image returned SERVFAIL before a restart.

### HAProxy

Install the plugin, initialize it and disable it before exporting the target. The HAProxy option supports the [5.0 model](https://github.com/opnsense/plugins/blob/master/net/haproxy/src/opnsense/mvc/app/models/OPNsense/HAProxy/HAProxy.xml). Each [pfSense pool](https://github.com/pfsense/FreeBSD-ports/blob/devel/net/pfSense-pkg-haproxy/files/usr/local/pkg/haproxy/haproxy.inc) needs direct, active HTTP or TCP listeners with explicit local IPv4 bindings. Listeners, backends and servers start disabled. The converter links them by new UUIDs and supports static IPv4 servers, weights, connection limits, backup servers and basic TCP health checks or no check.

Review timeouts, address ownership, port collisions, forwarding headers and firewall policy. Rebuild TLS, authentication, shared listeners, ACLs, actions and advanced directives separately. Unsupported settings skip the affected pool. Check the plugin's generated configuration and test each service on an isolated target before activation.

### Monitoring and administration

Install and initialize destination plugins, leave them disabled and export a fresh target backup before selecting plugin settings. Review the generated configuration before enabling any daemon.

| Setting | What to inspect |
|---|---|
| LLDP | Check the exact physical port list and passive CDP, EDP, FDP and SONMP settings. Active or version-specific protocol modes require manual setup. |
| Zabbix Agent | A plain profile needs a hostname, server list and explicit local listening address. Check the active servers, polling and buffering. Configure encryption, custom parameters and privileged checks separately. Encrypted profiles are skipped. |
| Net-SNMP | Verify the location, contact and local IPv4 UDP 161 listeners. Configure communities, authentication, access controls, traps and SNMPv3 before enabling. |
| Remote syslog | Confirm the application list on each disabled destination. Some pfSense categories span several programs. System and authentication selections require manual filters unless all logs are selected. Review source address, severity and facilities. |
| Local accounts | Imported users remain disabled and keep valid expiration dates in MM/DD/YYYY format. Recreate access credentials and privileges separately. Web administration can optionally adopt a shorter session timeout of 5–240 minutes. |

### Dynamic DNS

Install the compatible plugin before exporting the target XML. The converter creates disabled accounts and keeps the existing service state. Its provider mapping covers ChangeIP, Cloudflare, DigitalOcean, DNS-O-Matic, DuckDNS, DynDNS2, Dynu, easyDNS, FreeDNS, Gandi, GoDaddy, HE.net DNS, HE.net Tunnel Broker, Loopia, Namecheap, No-IP, OVH, Porkbun, SPDYN, STRATO and ZoneEdit. The installed backend determines which providers and options can run. Check credentials, required zones, API token format, wildcard handling and TTL. Raw credentials require the service secrets option. A disabled account still contains any imported secrets.

For pfSense provider names ending in `-v6`, the separate IPv6 option sets `web_ipify-ipv6` for Cloudflare, DigitalOcean, easyDNS, FreeDNS, Gandi, GoDaddy, HE.net DNS, No-IP, Porkbun and SPDYN. If enabled later on the router, the account checks its public address using HTTPS at api6.ipify.org. The conversion itself stays offline. Verify the provider supports AAAA updates and that the source interface has the intended public address. A and AAAA accounts may share a hostname. Unknown address families and duplicate updates need review. Custom update URLs and scripts are excluded.

### ISP-specific WAN settings

On a matching WAN DHCP setup, opt in to copy a list of IPv4 DHCP servers whose leases the router should reject. Existing destination policies are preserved on conflict. Packet priorities follow [pfSense numeric values](https://github.com/pfsense/pfsense/blob/master/src/etc/inc/globals.inc) for enabled DHCP clients. For example, `vo` becomes 5. The IPv6 choice requires dynamic IPv6 migration. Check the priority on the ISP link after restore.

The advanced DHCPv4 client option copies six timing fields and selected request and require lists. It accepts only a client identifier or class identifier as a restricted quoted string or colon-separated hexadecimal bytes. These values can identify your subscription. Protect the merged XML. The converter skips the advanced group if it encounters unsupported directives, conflicting target settings, file overrides or a source server rejection list that was left out. Check the generated lease request and keep console access available.

The separate **physical WAN MAC override** option copies only an explicitly configured unicast address to an enabled physical WAN with a migrated IPv4 assignment. It cannot recover the NIC’s factory address. Verify the NIC supports overrides and disconnect the old router before connecting the new one. Check other equipment for address conflicts.

### Dynamic IPv6

Select network changes and dynamic IPv6 together to transfer WAN DHCPv6 or SLAAC. A pfSense delegation size of `8` represents a /56. The converter checks each tracked prefix ID against that size, including existing OPNsense assignments, and maps tracking to identity association. Conflicting requests skip the group of dynamic IPv6 changes. Check ISP authentication, DUID, custom client options, router advertisements and which service is responsible for each subnet. Sending advertisements is a separate step. Static reservations with suffixes require the same static /64 on both sides.

**Preserve WAN DHCPv6 client ID** requires a successful WAN DHCPv6 conversion. It copies an explicit global DUID from the pfSense backup and can set the flag that prevents releasing a lease on shutdown. The converter strips the pfSense length prefix, supports Ethernet LLT and LL, enterprise and UUID identifiers, and leaves conflicting IDs, multiple DHCPv6 clients and invalid lengths for review. A generated ID that only exists on the old router’s disk cannot be recovered from XML. Protect the merged file. Disconnect the old router before connecting its replacement to the ISP. Verify the actual lease, delegated prefix and IAID after cutover.

**Offload settings** require network changes. The converter can disable checksum offload, TCP segmentation offload and large receive offload when pfSense explicitly disables them. Missing or false flags leave the destination alone. Check your NIC and hypervisor requirements separately.

### Stacked VLANs

Select network changes and **Create stacked QinQ VLANs** on a compatible target. The [pfSense QinQ editor](https://github.com/pfsense/pfsense/blob/master/src/usr/local/www/interfaces_qinq_edit.php) stores inner tags as a space-separated list. Portshift builds one outer device with the declared protocol and one 802.1Q device per member following [OPNsense interface generation](https://github.com/opnsense/core/blob/26.7/src/etc/inc/interfaces.inc). Select VLAN OPT assignment separately to bind missing OPT ports. A conflicting outer VLAN, missing tag type, duplicate or invalid member skips the stack. Check MTU, physical switch tagging, automatic interface groups and isolation before connecting the trunk.

### GRE and GIF

These tunnels provide encapsulation without encryption. Select **GRE and GIF devices** with network changes only after checking the parent interface assignment and both outer endpoints. A restore can create the tunnel, install routes and activate a newly assigned OPT interface. **Check the default routes from the console before connecting clients.** With no upstream gateway in the lab, both routers selected GRE as their IPv4 default route. Verify the remote address, source address, inner prefix, link MTU and peer configuration. Allow only the intended peers. Firewall rules remain disabled.

Each device needs a unique unused name and a compatible model in the destination. GRE supports a single inner IPv4 or IPv6 pair. GIF can carry a different inner address family and preserve the ECN flag. Plan dual-stack GRE, custom flags, asymmetric filtering, alternate local addresses and occupied OPT assignments manually. See rows 80 and 81 in the [comparison](exports/COMPARISON.md).

### WireGuard

1. Include package data on pfSense. For an assigned tunnel, the converter uses the interface IPs and MTU in preference to stale package addresses. Otherwise it reads the package address rows. Select key import to create tunnel instances and link peers.
2. Start with a disabled import. Compare interface assignments, public keys, listen ports, endpoint names, allowed networks, peer links, keepalive and MTU. Optional OPT creation leaves occupied ports alone. A new assignment for a disabled tunnel needs manual enablement.
3. Automatic routes and activation are separate choices. Standard automatic routing refuses default prefixes and combinations of enabled imported peers that cover a whole address family, including two /1 routes. Leave automatic routes off for full tunnels and configure policy routing manually. Review existing routes, overlapping prefixes and DNS. A new OPT uses the source interface description first, then the tunnel description, then the device name. Activation requires browser X25519 support to verify each active tunnel key pair, all its peers to map and at least one enabled peer. A source service explicitly marked off stays off for those imports.
4. To bind a WireGuard policy next hop, use a new active OPT assignment with key import and activation. Select the next-hop option and leave automatic routes off. The source interface needs one static gateway on the tunnel subnet covered by exactly one enabled peer. The converter binds the address on the WireGuard instance and leaves the gateway object disabled. Review and enable it separately. Check the endpoint route before routing clients over the VPN. For a /32 or /128 tunnel, the extra nonlocal option accepts an explicit far gateway with one enabled peer and a fixed endpoint. OPNsense adds a host route to the next hop when the tunnel starts even while the gateway record is disabled. Check for conflicts with existing routes and direct networks.
5. Activation can start a VPN immediately. Check WAN and tunnel rules, forwarding, NAT and return routes. Verify the handshake and test traffic in both directions before cutover. See the [isolated tunnel test](LAB-VALIDATION.md).

#### Staging a WireGuard full tunnel

Select private keys, automatic routes and **Stage a disabled full tunnel**. Leave activation and gateway binding off. This narrow option is for one imported tunnel and one enabled source peer on an empty WireGuard destination. Allowed IPs must be explicit `0.0.0.0/0`, `::/0` or both. Each family needs a tunnel address. A fixed peer IP must be on the enabled static WAN subnet or have an existing active /32 or /128 route through an enabled on-link WAN gateway. A hostname, split default or ambiguous path needs manual routing.

Both the tunnel and the peer stay disabled. [OPNsense installs pairs of /1 routes](https://github.com/opnsense/core/blob/26.7/src/opnsense/scripts/wireguard/wg-service-control.php) on activation. Check the endpoint route in the live routing table, LAN management access, DNS, firewall policy, NAT, return traffic and behavior if the VPN stops. This option does not provide leak protection. Test activation with console access on an isolated target.

### OpenVPN and IPsec

The converter stages these profiles disabled. Select trust and private keys only for a trusted offline conversion. Client passwords and IPsec shared secrets require a separate selection. Inspect authentication mode and certificate use, verify the remote peer and configure missing credentials before enabling any profile.

For OpenVPN, verify the tunnel network, key direction, route pushes and client isolation. Dynamic peer IP on either side sets both `persist-remote-ip` and `float`. Review whether the peer should be able to change address. ToS passthrough is independent. Server certificate depths 1–5 transfer. An omitted depth in a TLS server mode defaults to one, while an explicitly empty depth stays unset.

For user authentication, only an explicit, single **Local Database** backend transfers. External, mixed and missing backends skip the affected user-authenticated servers and dependent client overrides. TLS plus user authentication requires a client certificate and can preserve strict username matching. **A password-only source server stays password-only.** It requires a server certificate but allows clients without certificates. Both types start disabled.

TUN servers with local user authentication can use the username as common name. Review the eligible accounts on the destination and rebuild any required group restrictions before enabling the server. Test one authorized user and confirm that invalid credentials and mismatched names are rejected as intended. Verify each client-specific override with the resulting common name.

For IPsec, check the global service switch, both the connection and child settings, local and remote selectors, and the route to the remote subnet. Both require appropriate firewall policies. The [lab notes](LAB-VALIDATION.md) describe the specific working test configurations.

## CSV shortcuts

The [ten sample files](examples/) use synthetic data. Download a sample, keep the header and replace the data row. The URL table example uses a placeholder. Keep the feed disabled until you have verified its contents.

Headers are case-insensitive. Spaces, underscores and hyphens within a header are ignored. Use just one alternative per field. For example, `mac` and `hw_address` in the same file are ambiguous. For the `disabled` column, `yes`, `true`, `on` and `1` mean disabled. Blank, `no`, `false`, `off` and `0` mean enabled. Disabled reservations and aliases are skipped. Disabled DNS hosts remain off even if you select publication.

CSV cannot represent a complete router backup. Use a UTF-8 header row and comma, semicolon or tab delimiters. Extra columns appear in the field comparison and are omitted from the converted data. The first example converts to Dnsmasq Hosts CSV without a target backup, or adds entries to a Dnsmasq model with a target. The alias example requires a destination with the firewall alias model.

```csv
mac,ipaddr,hostname,domain,descr
02:00:00:00:00:01,192.168.1.10,printer,home.arpa,"Office, east"
```

```csv
name,type,address,descr
web_ports,port,80 443,Web ports
office_net,network,192.168.1.0/24,Office
servers,host,192.168.1.5 192.168.1.6,Servers
```

For a URL table, include an additional `updatefreq` column in days and one HTTPS URL per record. Feeds start disabled. Verify the endpoint and content before enabling.

Eight more layouts can be merged with a full target XML. Use one table per file and keep each reviewed output as the destination for the next table. These examples use documentation addresses.

| Table | Required header | Example row | Destination |
|---|---|---|---|
| Kea IPv4 | `interface,mac,ipaddr` | `lan,02:00:00:00:02:01,192.168.1.23` | Select Kea for DHCPv4. A matching subnet must exist. |
| Kea IPv6 | `interface,duid,ipaddrv6` | `lan,00:03:00:01:02:11:33:44:55:66,2001:db8:5::23` | Matching subnet required. Optional `pdprefix` must be inside it. |
| DNS host | `host,domain,ip` | `printer,lab.test,192.168.1.23` | Unbound, disabled by default. Quote lists of IPs. |
| Gateway | `name,interface,gateway` | `OFFICE,lan,192.168.1.5` | Disabled. Optional `weight` and `monitor`. |
| Static route | `network,gateway` | `10.30.0.0/16,OFFICE` | Disabled. Import the matching gateway first. |
| Firewall rule | `action,interface,protocol,source,destination` | `block,lan,TCP,lan,192.0.2.21` | Staged disabled. Use `any` for an unrestricted endpoint. |
| Port forward | `interface,protocol,source,destination,destinationport,target,localport` | `wan,tcp,any,wanip,8443,192.168.1.80,443` | Disabled with no automatic pass rule. |
| Wake-on-LAN | `interface,mac` | `lan,02:00:00:00:00:19` | Requires os-wol. Omit hostname and IP columns. |

For [firewall CSV](examples/firewall.csv), choose `pass`, `block` or `reject`. Add `ipprotocol` (inet, inet6 or inet46), `direction`, `sourceport`, `destinationport` and `log` (0 or 1) as needed. Defaults are inbound IPv4 with logging off. Import referenced aliases first. A blank required field or an unrecognized populated column skips that rule to avoid dropping a constraint. Review ordering and existing allow rules. The [port forward](examples/forwards.csv) and [Wake-on-LAN](examples/wol.csv) layouts also skip rows with unsupported populated columns. Test forwarded services with both allowed and disallowed clients.

All layouts accept `descr` or `description`. Use `lan`, `wan` or `opt1` style interface IDs. The [comparison](conversion-coverage.csv) includes optional fields. Each CSV review shows skipped records and the field counts. Unknown columns are excluded from the output.

Import a Hosts CSV under Services → Dnsmasq DNS & DHCP → Hosts after checking for conflicts. Import can update existing records.

## Development

Run `python3 -m http.server 8000 --bind 127.0.0.1` from the repository for local development. Run `python3 test.py` with Playwright for Python and Chromium installed. Tests use synthetic data.

See the [Dnsmasq model](https://github.com/opnsense/core/blob/master/src/opnsense/mvc/app/models/OPNsense/Dnsmasq/Dnsmasq.xml), [Hosts CSV controller](https://github.com/opnsense/core/blob/master/src/opnsense/mvc/app/controllers/OPNsense/Dnsmasq/Api/SettingsController.php), [Alias model](https://github.com/opnsense/core/blob/master/src/opnsense/mvc/app/models/OPNsense/Firewall/Alias.xml).

### Regenerating the comparison

Run `python3 -B coverage_export.py exports` with Python 3.10 or later and openpyxl installed to write the Markdown checklist, filterable workbook and comparison CSV. The script reads the public reference CSV and resolves line numbers in the current browser code. It does not use backup files. These optional development dependencies are unnecessary when running the converter.

To rebuild the downloadable ZIP as well, run `python3 -B build_release.py` from the repository root. It regenerates the comparison files, bundles the named public files and runs the browser suite on the extracted copy. The release needs Playwright and a Chromium executable named `chromium` on the path. The optional model checks run if `OPNSENSE_MODELS` points to an absolute directory. Review the examples before publishing. Never replace them with router data.

### Optional model checks

Set OPNSENSE_MODELS to a local directory of upstream model XML files and run `python3 -B test.py`. Place the following files directly in that directory, with no backups or unrelated XML. Use the revisions linked in COVERAGE.md.

- From core under src/opnsense/mvc/app/models/OPNsense, use Firewall/{Alias,DNat,Filter,Schedule,Group}, Dnsmasq/Dnsmasq, Unbound/Unbound, Interfaces/{Vlan,Vip,Bridge,Lagg,Gre,Gif,Neighbor,Settings}, Routes/Route, Routing/{Gateways,GatewayGroups}, Core/{Tunables,Hasync}, Auth/{User,Group}, Trust/{Ca,Cert}, Radvd/Radvd, DHCRelay/DHCRelay, CaptivePortal/CaptivePortal, Kea/{KeaDhcpv4,KeaDhcpv6}, Cron/Cron, Wireguard/{Client,Server}, OpenVPN/OpenVPN, IPsec/{Swanctl,IPsec}, TrafficShaper/TrafficShaper and Syslog/Syslog. Keep the .xml extension. Use distinct filenames for Firewall/Group and Auth/Group, such as Group.xml and AuthGroup.xml.
- From plugins use the models HAProxy/HAProxy.xml from net/haproxy, Wol/Wol.xml from net/wol, DynDNS/DynDNS.xml from dns/ddclient, Netsnmp/General.xml from net-mgmt/net-snmp, Lldpd/General.xml from net-mgmt/lldpd and ZabbixAgent/ZabbixAgent.xml from net-mgmt/zabbix-agent. Give the two General.xml files distinct names.

The optional pass matches synthetic XML paths, selected enumerations and missing required fields on UUID records. It skips legacy system and interface values without matching models. It cannot check live dynamic choices or replace a test restore.
