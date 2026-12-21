"""Write an editable single-plate Bambu Studio 3MF with per-volume filament IDs."""
import json
from xml.etree import ElementTree as ET
from zipfile import ZipFile, ZIP_DEFLATED, ZipInfo

TYPES = """<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">
<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>
<Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/>
<Default Extension="png" ContentType="image/png"/>
<Default Extension="config" ContentType="application/octet-stream"/>
</Types>"""
RELS = """<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
<Relationship Target="/3D/3dmodel.model" Id="rel1" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/>
<Relationship Target="/Metadata/thumbnail.png" Id="rel2" Type="http://schemas.openxmlformats.org/package/2006/relationships/metadata/thumbnail"/>
</Relationships>"""


def metadata(parent, **items):
    for key, value in items.items():
        ET.SubElement(parent, 'metadata', key=key, value=str(value))


def add_mesh(resources, number, mesh):
    item = ET.SubElement(resources, 'object', id=str(number), type='model')
    shape = ET.SubElement(item, 'mesh')
    vertices = ET.SubElement(shape, 'vertices')
    for x, y, z in mesh.vertices:
        ET.SubElement(vertices, 'vertex', x=f'{x:.8g}', y=f'{y:.8g}', z=f'{z:.8g}')
    triangles = ET.SubElement(shape, 'triangles')
    for a, b, c in mesh.faces:
        ET.SubElement(triangles, 'triangle', v1=str(a), v2=str(b), v3=str(c))


def write_project(output, settings, core, lid, panel):
    model = ET.Element('model', unit='millimeter',
        xmlns='http://schemas.microsoft.com/3dmanufacturing/core/2015/02',
        **{'xml:lang':'en-US', 'xmlns:BambuStudio':'http://schemas.bambulab.com/package/2021'})
    ET.SubElement(model, 'metadata', name='Application').text = 'BambuStudio-02.09.02.65'
    ET.SubElement(model, 'metadata', name='BambuStudio:3mfVersion').text = '1'
    resources = ET.SubElement(model, 'resources')
    build = ET.SubElement(model, 'build')
    config = ET.Element('config')
    plate = ET.Element('plate')
    metadata(plate, plater_id=1, plater_name='Mandelbrick', locked='false',
             filament_maps='1 1 1 1', filament_volume_maps='0 0 0 0')

    objects = [('Shell', 69, 200, [core]), ('Lid', 146, 208, [lid])]
    objects.extend((f'Panel {i}', x, 10, panel) for i,x in enumerate((55,128,201),1))
    labels = ('Graphite', 'Scarlet diffuser', 'Gold trim', 'White insignia')
    number = 1
    for name, x, y, volumes in objects:
        parent = str(number+len(volumes))
        group = ET.Element('object', id=parent, type='model', name=name)
        components = ET.SubElement(group, 'components')
        record = ET.SubElement(config, 'object', id=parent)
        metadata(record, name=name, extruder=1)
        for color, volume in enumerate(volumes,1):
            add_mesh(resources, number, volume)
            ET.SubElement(components, 'component', objectid=str(number))
            part = ET.SubElement(record, 'part', id=str(number), subtype='normal_part')
            metadata(part, name=labels[color-1], extruder=color)
            number += 1
        resources.append(group)
        ET.SubElement(build, 'item', objectid=parent, printable='1',
                      transform=f'1 0 0 0 1 0 0 0 1 {x} {y} 0')
        metadata(ET.SubElement(plate, 'model_instance'), object_id=parent,
                 instance_id=0, identify_id=parent)
        number += 1
    config.append(plate)

    project = dict(settings['overrides'], printer_model='Bambu Lab P2S',
        printer_settings_id='Bambu Lab P2S 0.4 nozzle', nozzle_diameter=['0.4'],
        print_settings_id=settings['process'], filament_settings_id=[settings['filament']]*4,
        filament_type=['PLA']*4, filament_ids=['GFA00']*4, filament_colour=settings['colors'],
        filament_map=['1']*4, wipe_tower_x=['184'], wipe_tower_y=['190'],
        prime_tower_width='35', version='02.09.02.65',
        printable_area=['0x0','256x0','256x256','0x256'], printable_height='256',
        printer_technology='FFF', printer_variant='0.4', single_extruder_multi_material='1',
        filament_diameter=['1.75']*4, filament_vendor=['Bambu Lab']*4,
        default_filament_profile=[settings['filament']], default_print_profile=settings['process'],
        different_settings_to_system=[';'.join(settings['overrides'])] + ['']*5, inherits_group=['']*6,
        filament_map_2=['1']*4, filament_nozzle_map=['1']*4,
        filament_diameter_map=['0.4']*4, flush_volumes_vector=['140']*8,
        flush_volumes_matrix=[str(n) for n in (0,520,580,720,360,0,460,650,
                                               340,400,0,520,300,340,340,0)])
    with ZipFile(output/'scarlet-mandelbrick.3mf', 'w') as archive:
        for name, data in {
            '[Content_Types].xml': TYPES, '_rels/.rels': RELS,
            '3D/3dmodel.model': ET.tostring(model, encoding='utf-8', xml_declaration=True),
            'Metadata/model_settings.config': ET.tostring(config, encoding='utf-8', xml_declaration=True),
            'Metadata/project_settings.config': json.dumps(project),
            'Metadata/thumbnail.png': (output/'preview.png').read_bytes()
        }.items():
            archive.writestr(ZipInfo(name), data, compress_type=ZIP_DEFLATED)
