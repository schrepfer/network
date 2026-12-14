#!/usr/bin/env python3

import unittest
import ipaddress
import schema
import sys
import os
import argparse
from django import template

# Add local deps to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'deps'))

import config
import network

class ConfigValidationTest(unittest.TestCase):

  def test_valid_config(self):
    cfg = {
      'domain': 'test.domain',
      'name': 'LAN',
      'gateway': '0.0.0.1',
      'network': '10.10.0.0/16',
      'ntp': ['0.0.0.50'],
      'unifi': '0.0.0.50',
      'safe_dns': '0.0.0.49',
      'known_dns': '0.0.0.50',
      'dns_servers': ['0.0.0.1'],
      'ns': '0.0.0.50',
      'mail': '0.0.0.50',
      'dynamic': {
        'start': '0.0.100.0',
        'end': '0.0.101.255',
        'format': 'host-{}',
      },
      'vlans': [
        {
          'name': 'VLAN30',
          'gateway': '10.30.0.1',
          'network': '10.30.0.0/16',
          'dynamic': {
            'start': '0.0.100.0',
            'end': '0.0.100.255',
            'format': 'vlan30-{}',
          },
          'hosts': [
            {
              'hardware': '00:11:22:33:44:55',
              'ip': '0.0.0.99',
              'hostname': 'vlan30-host',
            }
          ]
        }
      ],
      'hosts': [
        {
          'hardware': 'aa:bb:cc:dd:ee:ff',
          'ip': '0.0.0.50',
          'hostname': 'core-host',
        }
      ]
    }
    # Should validate without error
    validated = config.SCHEMA.validate(cfg)
    self.assertEqual(config.validate(validated), validated)

  def test_duplicate_global_hostname(self):
    cfg = {
      'domain': 'test.domain',
      'name': 'LAN',
      'gateway': '0.0.0.1',
      'network': '10.10.0.0/16',
      'ntp': ['0.0.0.50'],
      'unifi': '0.0.0.50',
      'safe_dns': '0.0.0.49',
      'known_dns': '0.0.0.50',
      'dns_servers': ['0.0.0.1'],
      'ns': '0.0.0.50',
      'mail': '0.0.0.50',
      'dynamic': {
        'start': '0.0.100.0',
        'end': '0.0.101.255',
        'format': 'host-{}',
      },
      'vlans': [
        {
          'name': 'VLAN30',
          'gateway': '10.30.0.1',
          'network': '10.30.0.0/16',
          'dynamic': {
            'start': '0.0.100.0',
            'end': '0.0.100.255',
            'format': 'vlan30-{}',
          },
          'hosts': [
            {
              'hardware': '00:11:22:33:44:55',
              'ip': '0.0.0.99',
              'hostname': 'duplicate-name', # Duplicate!
            }
          ]
        }
      ],
      'hosts': [
        {
          'hardware': 'aa:bb:cc:dd:ee:ff',
          'ip': '0.0.0.50',
          'hostname': 'duplicate-name', # Duplicate!
        }
      ]
    }
    validated = config.SCHEMA.validate(cfg)
    with self.assertRaises(config.ConfigError) as ctx:
      config.validate(validated)
    self.assertIn("already used", str(ctx.exception))

  def test_duplicate_global_hardware(self):
    cfg = {
      'domain': 'test.domain',
      'name': 'LAN',
      'gateway': '0.0.0.1',
      'network': '10.10.0.0/16',
      'ntp': ['0.0.0.50'],
      'unifi': '0.0.0.50',
      'safe_dns': '0.0.0.49',
      'known_dns': '0.0.0.50',
      'dns_servers': ['0.0.0.1'],
      'ns': '0.0.0.50',
      'mail': '0.0.0.50',
      'dynamic': {
        'start': '0.0.100.0',
        'end': '0.0.101.255',
        'format': 'host-{}',
      },
      'vlans': [
        {
          'name': 'VLAN30',
          'gateway': '10.30.0.1',
          'network': '10.30.0.0/16',
          'dynamic': {
            'start': '0.0.100.0',
            'end': '0.0.100.255',
            'format': 'vlan30-{}',
          },
          'hosts': [
            {
              'hardware': 'aa:bb:cc:dd:ee:ff', # Duplicate!
              'ip': '0.0.0.99',
              'hostname': 'vlan-host',
            }
          ]
        }
      ],
      'hosts': [
        {
          'hardware': 'aa:bb:cc:dd:ee:ff', # Duplicate!
          'ip': '0.0.0.50',
          'hostname': 'core-host',
        }
      ]
    }
    validated = config.SCHEMA.validate(cfg)
    with self.assertRaises(config.ConfigError) as ctx:
      config.validate(validated)
    self.assertIn("already used", str(ctx.exception))

  def test_duplicate_local_ip_same_segment(self):
    cfg = {
      'domain': 'test.domain',
      'name': 'LAN',
      'gateway': '0.0.0.1',
      'network': '10.10.0.0/16',
      'ntp': ['0.0.0.50'],
      'unifi': '0.0.0.50',
      'safe_dns': '0.0.0.49',
      'known_dns': '0.0.0.50',
      'dns_servers': ['0.0.0.1'],
      'ns': '0.0.0.50',
      'mail': '0.0.0.50',
      'dynamic': {
        'start': '0.0.100.0',
        'end': '0.0.101.255',
        'format': 'host-{}',
      },
      'vlans': [],
      'hosts': [
        {
          'hardware': 'aa:bb:cc:dd:ee:11',
          'ip': '0.0.0.50', # Duplicate IP!
          'hostname': 'host1',
        },
        {
          'hardware': 'aa:bb:cc:dd:ee:22',
          'ip': '0.0.0.50', # Duplicate IP!
          'hostname': 'host2',
        }
      ]
    }
    validated = config.SCHEMA.validate(cfg)
    with self.assertRaises(config.ConfigError) as ctx:
      config.validate(validated)
    self.assertIn("already used in this network segment", str(ctx.exception))

  def test_allow_duplicate_relative_ip_different_segments(self):
    cfg = {
      'domain': 'test.domain',
      'name': 'LAN',
      'gateway': '0.0.0.1',
      'network': '10.10.0.0/16',
      'ntp': ['0.0.0.50'],
      'unifi': '0.0.0.50',
      'safe_dns': '0.0.0.49',
      'known_dns': '0.0.0.50',
      'dns_servers': ['0.0.0.1'],
      'ns': '0.0.0.50',
      'mail': '0.0.0.50',
      'dynamic': {
        'start': '0.0.100.0',
        'end': '0.0.101.255',
        'format': 'host-{}',
      },
      'vlans': [
        {
          'name': 'VLAN30',
          'gateway': '10.30.0.1',
          'network': '10.30.0.0/16',
          'dynamic': {
            'start': '0.0.100.0',
            'end': '0.0.100.255',
            'format': 'vlan30-{}',
          },
          'hosts': [
            {
              'hardware': '00:11:22:33:44:55',
              'ip': '0.0.0.50', # Same relative IP but in VLAN30!
              'hostname': 'vlan30-host',
            }
          ]
        }
      ],
      'hosts': [
        {
          'hardware': 'aa:bb:cc:dd:ee:ff',
          'ip': '0.0.0.50', # Same relative IP in core!
          'hostname': 'core-host',
        }
      ]
    }
    # Should pass validation because they are in different segments
    validated = config.SCHEMA.validate(cfg)
    self.assertEqual(config.validate(validated), validated)

  def test_invalid_vlan_name(self):
    cfg = {
      'name': 'LAN30 with spaces', # Invalid!
    }
    with self.assertRaises(schema.SchemaError):
      config.Name().validate(cfg['name'])

  def test_invalid_hostname(self):
    invalid_names = ['UPPERCASE', 'host_with_underscore', 'host.', '-host', '']
    for name in invalid_names:
      with self.subTest(name=name):
        with self.assertRaises(schema.SchemaError):
          config.Hostname().validate(name)

class NetworkModelTest(unittest.TestCase):

  def setUp(self):
    self.cfg = {
      'domain': 'test.domain',
      'name': 'LAN',
      'gateway': '0.0.0.1',
      'network': '10.10.0.0/16',
      'ntp': ['0.0.0.50'],
      'unifi': '0.0.0.50',
      'safe_dns': '0.0.0.49',
      'known_dns': '0.0.0.50',
      'dns_servers': ['0.0.0.1'],
      'ns': '0.0.0.50',
      'mail': '0.0.0.50',
      'dynamic': {
        'start': '0.0.100.0',
        'end': '0.0.101.255',
        'format': 'host-{}',
      },
      'vlans': [
        {
          'name': 'VLAN30',
          'gateway': '10.30.0.1',
          'network': '10.30.0.0/16',
          'dynamic': {
            'start': '0.0.100.0',
            'end': '0.0.100.255',
            'format': 'vlan30-{}',
          },
          'hosts': [
            {
              'hardware': '00:11:22:33:44:55',
              'ip': '0.0.0.99',
              'hostname': 'vlan30-host',
            }
          ]
        }
      ],
      'hosts': [
        {
          'hardware': 'aa:bb:cc:dd:ee:ff',
          'ip': '0.0.0.50',
          'hostname': 'core-host',
        }
      ]
    }
    self.core_net = network.Network(self.cfg)
    self.vlan_net = network.Network(self.cfg['vlans'][0], parent=self.core_net)

  def test_ip_resolution(self):
    # Core relative IP
    self.assertEqual(str(self.core_net['0.0.0.50']), '10.10.0.50')
    # VLAN relative IP (VLAN subnet is 10.30.0.0/16)
    self.assertEqual(str(self.vlan_net['0.0.0.99']), '10.30.0.99')
    # Absolute IP
    self.assertEqual(str(self.vlan_net['8.8.8.8']), '8.8.8.8')

  def test_parent_fallback(self):
    # VLAN doesn't define domain, should fallback to core
    self.assertEqual(self.vlan_net.domain, 'test.domain')
    # VLAN doesn't define safe_dns, should fallback to core's resolved safe_dns
    self.assertEqual(str(self.vlan_net.safe_dns), '10.10.0.49')

  def test_dhcp_server_derived_from_name(self):
    self.assertEqual(self.core_net.dhcp_server, 'dhcp-lan')
    self.assertEqual(self.vlan_net.dhcp_server, 'dhcp-vlan30')

  def test_properties(self):
    self.assertEqual(str(self.core_net.gateway), '10.10.0.1')
    self.assertEqual(str(self.vlan_net.gateway), '10.30.0.1')
    self.assertEqual(str(self.vlan_net.dynamic_start), '10.30.100.0')

class ContextPreparationTest(unittest.TestCase):

  def setUp(self):
    self.cfg = {
      'domain': 'test.domain',
      'name': 'LAN',
      'gateway': '0.0.0.1',
      'network': '10.10.0.0/16',
      'ntp': ['0.0.0.50'],
      'unifi': '0.0.0.50',
      'safe_dns': '0.0.0.49',
      'known_dns': '0.0.0.50',
      'dns_servers': ['0.0.0.1'],
      'ns': '0.0.0.50',
      'mail': '0.0.0.50',
      'dynamic': {
        'start': '0.0.100.0',
        'end': '0.0.101.255',
        'format': 'host-{}',
      },
      'vlans': [
        {
          'name': 'VLAN30',
          'gateway': '10.30.0.1',
          'network': '10.30.0.0/16',
          'hosts': [
            {'hostname': 'vlan30-host-2', 'ip': '0.0.0.100'},
            {'hostname': 'vlan30-host-1', 'ip': '0.0.0.50'}
          ]
        }
      ],
      'hosts': [
        {'hostname': 'core-host-2', 'ip': '0.0.0.50'},
        {'hostname': 'core-host-1', 'ip': '0.0.0.10'}
      ]
    }
    self.args = argparse.Namespace(time=12345)

  def test_prepare_context_sorting(self):
    ctx = network.prepare_context(self.cfg, self.args)

    # Verify global hosts are sorted by IP
    self.assertEqual(ctx['hosts'][0]['hostname'], 'core-host-1')
    self.assertEqual(ctx['hosts'][1]['hostname'], 'core-host-2')

    # Verify VLAN hosts are sorted by IP
    vlan30 = ctx['vlans'][0]
    self.assertEqual(vlan30.cfg['hosts'][0]['hostname'], 'vlan30-host-1')
    self.assertEqual(vlan30.cfg['hosts'][1]['hostname'], 'vlan30-host-2')

  def test_prepare_context_resolution(self):
    ctx = network.prepare_context(self.cfg, self.args)

    # Verify IP resolution
    self.assertEqual(str(ctx['hosts'][0]['ip']), '10.10.0.10')
    self.assertEqual(str(ctx['gateway']), '10.10.0.1')

    vlan30 = ctx['vlans'][0]
    self.assertEqual(str(vlan30.cfg['hosts'][0]['ip']), '10.30.0.50')
    self.assertEqual(str(vlan30.gateway), '10.30.0.1')


class TemplateRenderingTest(unittest.TestCase):

  def setUp(self):
    self.register = template.Library()
    self.register.filter('format', lambda v, fmt: v.format(fmt))

    # Minimal context
    self.context = {
      'domain': 'test.domain',
      'name': 'LAN',
      'hosts': [
        {'hostname': 'host1', 'ip': '10.10.0.10', 'hardware': '11:22:33:44:55:66', 'description': 'Desc 1', 'aliases': ['alias1']}
      ],
      'vlans': [
        {
          'name': 'VLAN30',
          'description': 'IoT',
          'cfg': {
            'hosts': [
              {'hostname': 'vlan-host1', 'ip': '10.30.0.10', 'hardware': 'aa:bb:cc:dd:ee:ff', 'description': 'VLAN Desc 1'}
            ]
          }
        },
        {
          'name': 'VLAN40',
          'description': 'Empty VLAN',
          'cfg': {} # No hosts
        }
      ]
    }

  def test_index_html_rendering(self):
    # We can read the actual template file
    tmpl_path = os.path.join(os.path.dirname(__file__), 'templates/var/www/html/index.html.tmpl')
    with open(tmpl_path, 'r') as f:
      tmpl_content = f.read()

    rendered = network.render_template(tmpl_content, self.context, self.register)

    # Assertions
    self.assertIn('<h2>LAN</h2>', rendered)
    self.assertIn('host1', rendered)
    self.assertIn('10.10.0.10', rendered)
    self.assertIn('11:22:33:44:55:66', rendered)
    self.assertIn('Desc 1', rendered)
    self.assertIn('alias1', rendered)

    # VLAN30 has hosts, should have header and table
    self.assertIn('<h2>VLAN30 - IoT</h2>', rendered)
    self.assertIn('vlan-host1', rendered)
    self.assertIn('10.30.0.10', rendered)

    # VLAN40 has no hosts, should NOT have header or table
    self.assertNotIn('VLAN40', rendered)
    self.assertNotIn('Empty VLAN', rendered)

  def test_index_html_hidden_hosts(self):
    tmpl_path = os.path.join(os.path.dirname(__file__), 'templates/var/www/html/index.html.tmpl')
    with open(tmpl_path, 'r') as f:
      tmpl_content = f.read()

    context = dict(self.context)
    context['hosts'] = [
      {'hostname': 'visible-host', 'ip': '10.10.0.10'},
      {'hostname': 'hidden-host', 'ip': '10.10.0.11', 'tags': ['hidden']}
    ]

    rendered = network.render_template(tmpl_content, context, self.register)

    self.assertIn('visible-host', rendered)
    self.assertNotIn('hidden-host', rendered)

  def test_mikrotik_rsc_rendering(self):
    raw_cfg = {
      'domain': 'x.wabb.it',
      'name': 'LAN',
      'gateway': '0.0.0.1',
      'network': '10.20.0.0/16',
      'ntp': ['0.0.0.50'],
      'unifi': '0.0.0.50',
      'safe_dns': '0.0.0.49',
      'known_dns': '0.0.0.1',
      'dns_servers': ['0.0.0.1'],
      'ns': '0.0.0.1',
      'mail': '0.0.0.50',
      'dynamic': {
        'start': '0.0.100.0',
        'end': '0.0.100.2',
        'format': 'goomba-{:d}',
      },
      'vlans': [
        {
          'name': 'VLAN30',
          'description': 'IoT',
          'gateway': '10.30.0.1',
          'network': '10.30.0.0/16',
          'dynamic': {
            'start': '0.0.100.0',
            'end': '0.0.100.1',
            'format': 'mechakoopa-{:d}',
          },
          'hosts': [
            {
              'hardware': '00:24:b1:0e:76:ec',
              'ip': '0.0.2.20',
              'hostname': 'chargepoint',
              'aliases': ['charger'],
            },
          ],
        },
        {
          'name': 'VLAN40',
          'description': 'Kids',
          'gateway': '10.40.0.1',
          'network': '10.40.0.0/16',
          'tags': ['safe'],
          'dynamic': {
            'start': '0.0.100.0',
            'end': '0.0.100.1',
            'format': 'koopa-{:d}',
          },
          'hosts': [
            {
              'hardware': 'f0:2f:4b:4c:cf:94',
              'ip': '0.0.2.39',
              'hostname': 'matilda-ipad',
              'tags': ['safe'],
            },
          ],
        },
        {
          'name': 'VLAN50',
          'description': 'Guest',
          'gateway': '10.50.0.1',
          'network': '10.50.0.0/16',
          'dynamic': {
            'start': '0.0.100.0',
            'end': '0.0.100.1',
            'format': 'buzzybeetle-{:d}',
          },
        },
      ],
      'hosts': [
        {
          'hardware': 'd8:b3:70:83:f3:8c',
          'ip': '0.0.0.1',
          'hostname': 'thwomp',
          'aliases': ['router'],
        },
        {
          'hardware': 'f4:e2:c6:66:19:1d',
          'ip': '0.0.0.5',
          'hostname': 'petey-piranha',
          'aliases': ['es48-500w', 'switch'],
          'extra': [
            {
              'name': 'mgmt',
              'hardware': 'f4:e2:c6:66:19:1e',
              'ip': '0.0.0.6',
            },
          ],
        },
        {
          'ip': '0.0.0.50',
          'hostname': 'www',
          'aliases': ['mail'],
        },
        {
          'hardware': '7c:0a:3f:3e:03:8f',
          'ip': '0.0.3.2',
          'hostname': 'tv-2',
          'tags': ['hidden', 'safe'],
        },
      ],
    }

    validated = config.validate(config.SCHEMA.validate(raw_cfg))
    ctx = network.prepare_context(validated, argparse.Namespace(time=12345))

    tmpl_path = os.path.join(os.path.dirname(__file__), 'templates/tmp/mikrotik.rsc.tmpl')
    with open(tmpl_path, 'r') as f:
      rendered = network.render_template(f.read(), ctx, self.register)

    # DNS stale cleanup and core zone records
    self.assertIn('remove [find dynamic=no name~"(^|\\\\.)x\\\\.wabb\\\\.it\\$"]', rendered)
    self.assertIn('add name=ns.x.wabb.it address=10.20.0.1\n', rendered)
    self.assertIn('add name=x.wabb.it ns=ns.x.wabb.it type=NS\n', rendered)
    self.assertIn('add name=mail.x.wabb.it address=10.20.0.50\n', rendered)
    self.assertIn('add name=x.wabb.it mx-exchange=mail.x.wabb.it mx-preference=10 type=MX\n', rendered)
    # Never emit type=A (RouterOS 7 rejects it on some versions; A is the default)
    self.assertNotIn('type=A', rendered)
    # mail is an MX target A record, so www's mail alias must not emit a conflicting CNAME
    self.assertNotIn('add name=mail.x.wabb.it type=CNAME', rendered)

    # Host, CNAME aliases, extra NICs, and VLAN hosts in DNS
    self.assertIn('add name=petey-piranha.x.wabb.it address=10.20.0.5\n', rendered)
    self.assertIn('add name=es48-500w.x.wabb.it type=CNAME cname=petey-piranha.x.wabb.it\n', rendered)
    self.assertIn('add name=switch.x.wabb.it type=CNAME cname=petey-piranha.x.wabb.it\n', rendered)
    self.assertIn('add name=petey-piranha-mgmt.x.wabb.it address=10.20.0.6\n', rendered)
    self.assertIn('add name=switch-mgmt.x.wabb.it type=CNAME cname=petey-piranha-mgmt.x.wabb.it\n', rendered)
    self.assertIn('add name=chargepoint.x.wabb.it address=10.30.2.20\n', rendered)
    self.assertIn('add name=charger.x.wabb.it type=CNAME cname=chargepoint.x.wabb.it\n', rendered)
    self.assertIn('add name=thwomp.x.wabb.it address=10.20.0.1\n', rendered)
    self.assertIn('/ip dns cache flush\n', rendered)

    # Dynamic range entries are included in DNS
    self.assertIn('add name=goomba-0.x.wabb.it address=10.20.100.0\n', rendered)
    self.assertIn('add name=goomba-2.x.wabb.it address=10.20.100.2\n', rendered)
    self.assertIn('add name=mechakoopa-0.x.wabb.it address=10.30.100.0\n', rendered)
    self.assertIn('add name=koopa-0.x.wabb.it address=10.40.100.0\n', rendered)
    self.assertIn('add name=buzzybeetle-0.x.wabb.it address=10.50.100.0\n', rendered)

    # DHCP stale cleanup per derived server (including empty VLAN50), without per-MAC removes
    self.assertIn('remove [find dynamic=no server="dhcp-lan"]', rendered)
    self.assertIn('remove [find dynamic=no server="dhcp-vlan30"]', rendered)
    self.assertIn('remove [find dynamic=no server="dhcp-vlan40"]', rendered)
    self.assertIn('remove [find dynamic=no server="dhcp-vlan50"]', rendered)
    self.assertNotIn('dynamic=yes', rendered)

    # Uppercase MAC, host comment, and safe-dns-set only on non-safe networks
    self.assertIn('add address=10.20.0.5 mac-address=F4:E2:C6:66:19:1D server=dhcp-lan comment="petey-piranha"', rendered)
    self.assertIn('add address=10.20.0.6 mac-address=F4:E2:C6:66:19:1E server=dhcp-lan comment="petey-piranha-mgmt"', rendered)
    self.assertIn('add address=10.20.3.2 mac-address=7C:0A:3F:3E:03:8F server=dhcp-lan dhcp-option-set=safe-dns-set comment="tv-2"', rendered)
    self.assertIn('add address=10.30.2.20 mac-address=00:24:B1:0E:76:EC server=dhcp-vlan30 comment="chargepoint"', rendered)
    self.assertIn('add address=10.40.2.39 mac-address=F0:2F:4B:4C:CF:94 server=dhcp-vlan40 comment="matilda-ipad"', rendered)

    # Gateway IP and hosts without hardware are excluded from DHCP
    self.assertNotIn('comment="thwomp"', rendered)
    self.assertNotIn('comment="www"', rendered)

  def test_edgerouter_uppercases_network_names(self):
    raw_cfg = {
      'domain': 'test.domain',
      'name': 'lan',
      'gateway': '0.0.0.1',
      'network': '10.10.0.0/16',
      'ntp': ['0.0.0.50'],
      'unifi': '0.0.0.50',
      'safe_dns': '0.0.0.49',
      'known_dns': '0.0.0.1',
      'dns_servers': ['0.0.0.1'],
      'ns': '0.0.0.1',
      'mail': '0.0.0.50',
      'dynamic': {'start': '0.0.100.0', 'end': '0.0.100.1', 'format': 'dyn-{:d}'},
      'vlans': [
        {
          'name': 'vlan30',
          'gateway': '10.30.0.1',
          'network': '10.30.0.0/16',
          'dynamic': {'start': '0.0.100.0', 'end': '0.0.100.1', 'format': 'v30-{:d}'},
          'hosts': [{'hardware': '00:11:22:33:44:55', 'ip': '0.0.0.10', 'hostname': 'iot1'}],
        },
      ],
      'hosts': [{'hardware': 'aa:bb:cc:dd:ee:ff', 'ip': '0.0.0.2', 'hostname': 'host1'}],
    }
    validated = config.validate(config.SCHEMA.validate(raw_cfg))
    ctx = network.prepare_context(validated, argparse.Namespace(time=12345))

    tmpl_path = os.path.join(os.path.dirname(__file__), 'templates/tmp/edgerouter.txt.tmpl')
    with open(tmpl_path, 'r') as f:
      rendered = network.render_template(f.read(), ctx, self.register)

    self.assertIn('shared-network-name VLAN30 subnet 10.30.0.0/16', rendered)
    self.assertIn('shared-network-name LAN subnet 10.10.0.0/16', rendered)

  def test_mikrotik_rsc_emits_mail_a_record_when_not_aliased(self):
    raw_cfg = {
      'domain': 'test.domain',
      'name': 'LAN1',
      'gateway': '0.0.0.1',
      'network': '10.10.0.0/16',
      'ntp': ['0.0.0.50'],
      'unifi': '0.0.0.50',
      'safe_dns': '0.0.0.49',
      'known_dns': '0.0.0.1',
      'dns_servers': ['0.0.0.1'],
      'ns': '0.0.0.1',
      'mail': '0.0.0.50',
      'dynamic': {'start': '0.0.100.0', 'end': '0.0.100.1', 'format': 'dyn-{:d}'},
      'vlans': [],
      'hosts': [{'ip': '0.0.0.50', 'hostname': 'server'}],
    }
    validated = config.validate(config.SCHEMA.validate(raw_cfg))
    ctx = network.prepare_context(validated, argparse.Namespace(time=12345))

    tmpl_path = os.path.join(os.path.dirname(__file__), 'templates/tmp/mikrotik.rsc.tmpl')
    with open(tmpl_path, 'r') as f:
      rendered = network.render_template(f.read(), ctx, self.register)

    self.assertIn('add name=mail.test.domain address=10.10.0.50\n', rendered)
    self.assertIn('add name=test.domain mx-exchange=mail.test.domain mx-preference=10 type=MX\n', rendered)

if __name__ == '__main__':
  unittest.main()
