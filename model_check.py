"""Optional structural checks against a directory of OPNsense model XML files.

Use only for the synthetic test fixtures. This does not run backend validators.
"""
from pathlib import Path
import xml.etree.ElementTree as ET


def check_models(directory, documents):
    fields = {}

    def index(model, path):
        for element in model:
            key = path + '/' + element.tag
            if element.get('type') and not any(c.get('type') for c in element):
                fields[key] = element
            else:
                index(element, key)

    for path in Path(directory).glob('*.xml'):
        model = ET.parse(path)
        mount = model.findtext('mount', '')
        if not mount.startswith('/'):
            continue
        mount = mount.lstrip('/')
        if mount.endswith('+'):
            mount = mount.rpartition('/')[0]
        index(model.find('items'), '/' + mount if mount else '')

    # Filter::serializeToConfig writes its volatile SNAT selector to this legacy path.
    for key, field in list(fields.items()):
        if key.startswith('/OPNsense/Firewall/Filter/') and key.endswith('/snat_mode'):
            fields['/nat/outbound/mode'] = field

    checked = set()

    def inspect(parent, path):
        for element in parent:
            key = path + '/' + element.tag
            if len(element):
                inspect(element, key)
                continue
            if not element.text and any(k.startswith(key + '/') for k in fields):
                continue
            # Legacy interface and general system fields have no standalone MVC model.
            if key not in fields and key.startswith(('/interfaces/', '/system/')):
                continue
            assert key in fields, f'Unknown model field or missing model file: {key}'
            checked.add(key)
            field = fields[key]
            options = field.find('OptionValues')
            if (element.text and options is not None and field.find('ConfigdPopulateAct') is None
                    and field.findtext('Multiple') != 'Y'):
                assert element.text in {v.get('value', v.tag) for v in options.iter() if not len(v)}, key

    for document in documents:
        root = ET.fromstring(document)
        inspect(root, '')
        for key, field in fields.items():
            if field.findtext('Required') != 'Y' or field.findtext('Default') or field.get('volatile'):
                continue
            path, _, name = key.lstrip('/').rpartition('/')
            if not path:
                continue
            for record in root.findall(path):
                if record.get('uuid'):
                    assert record.findtext(name), f'Missing required field: {key}'
    assert checked
    print(f'Checked {len(checked)} distinct model field paths')
