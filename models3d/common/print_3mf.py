"""Package explicitly selected, print-oriented binary STLs on rectangular plates.

Uses 3MF core meshes plus the Bambu Studio / OrcaSlicer plate convention.
The printer preset is optional. Standard 3MF readers can
import the meshes, but readers without plate support must arrange them.
"""
from dataclasses import dataclass
from pathlib import Path
import json
import math
import struct
import tempfile
import xml.etree.ElementTree as ET
import zipfile

CORE = 'http://schemas.microsoft.com/3dmanufacturing/core/2015/02'
REL = 'http://schemas.openxmlformats.org/package/2006/relationships'
CONTENT = 'http://schemas.openxmlformats.org/package/2006/content-types'
MODEL_REL = 'http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel'
# Only this exporter writes the manifest. Slicers rebuild the package when they
# save, so its absence marks a project that is no longer the generated one. The
# Makefile looks for the same name to decide whether to rebuild a project.
MANIFEST = 'Metadata/print_manifest.json'


def tag(name):
    return f'{{{CORE}}}{name}'


def stl_payload(path):
    data = Path(path).read_bytes()
    if len(data) < 84:
        raise ValueError(f'Incomplete binary STL: {path}')
    count = struct.unpack_from('<I', data, 80)[0]
    if not count or len(data) != 84 + count * 50:
        raise ValueError(f'Invalid binary STL: {path}')
    vertices, faces, lookup = [], [], {}
    for record in struct.iter_unpack('<12fH', data[84:]):
        face = []
        for offset in (3, 6, 9):
            point = tuple(record[offset:offset + 3])
            if not all(math.isfinite(value) for value in point):
                raise ValueError(f'Nonfinite STL vertex: {path}')
            if point not in lookup:
                lookup[point] = len(vertices)
                vertices.append(point)
            face.append(lookup[point])
        if len(set(face)) != 3:
            raise ValueError(f'Degenerate STL triangle: {path}')
        faces.append(tuple(face))
    return vertices, faces


def metadata(node, key, value):
    ET.SubElement(node, 'metadata', {'key': key, 'value': str(value)})


def xml_bytes(node):
    return ET.tostring(node, encoding='utf-8', xml_declaration=True)


@dataclass(frozen=True)
class PrintPlate:
    name: str
    rows: tuple[tuple[str, ...], ...]
    gap_mm: float = 0.0


def plate_centers(plate, dimensions, bed_size):
    """Center each row horizontally and center the complete stack vertically."""
    gap = plate.gap_mm
    if not plate.rows or not all(plate.rows) or not math.isfinite(gap) or gap < 0:
        raise ValueError(f'Invalid rows or clearance on {plate.name}')
    heights = [max(dimensions[name][1] for name in row) for row in plate.rows]
    widths = [sum(dimensions[name][0] for name in row) + gap * (len(row) - 1)
              for row in plate.rows]
    height = sum(heights) + gap * (len(heights) - 1)
    if max(widths) > bed_size[0] + 0.001 or height > bed_size[1] + 0.001:
        raise ValueError(f'Parts and clearance exceed the bed on {plate.name}')
    y = (bed_size[1] - height) / 2
    for row, width, row_height in zip(plate.rows, widths, heights):
        x = (bed_size[0] - width) / 2
        for name in row:
            part_width = dimensions[name][0]
            yield name, (x + part_width / 2, y + row_height / 2)
            x += part_width + gap
        y += row_height + gap


def is_slicer_save(path):
    """Report whether another program has rewritten a generated project."""
    try:
        with zipfile.ZipFile(path) as archive:
            return MANIFEST not in archive.namelist()
    except FileNotFoundError:
        return False
    except zipfile.BadZipFile:
        return True


def export_print_project(path, stl_paths, bed_size=(250.0, 255.0), *,
                         title='HockeyMON camera case printable parts', tpu_parts=(), plates=None,
                         bambu_printer_model=None, excluded_corner=None, inlays=None):
    """Pack STLs, optionally attaching flush inlays in their parent's STL frame.

    ``inlays`` maps a primary STL stem to (STL path, extruder slot) pairs.
    These meshes must lie within the parent bounds and rest on the bed; they
    become components of that object, retaining their shared coordinates.
    """
    path = Path(path)
    stl_paths = [Path(item) for item in stl_paths]
    if not stl_paths or len({p.stem for p in stl_paths}) != len(stl_paths):
        raise ValueError('3MF requires a nonempty, unique printable part list')
    inlays = inlays or {}
    if not set(inlays).issubset(p.stem for p in stl_paths):
        raise ValueError('Unknown inlay parent')
    flexible = set(tpu_parts)
    if not flexible.issubset(p.stem for p in stl_paths):
        raise ValueError('Unknown TPU part in print project')
    if len(bed_size) != 2 or not all(math.isfinite(value) and value > 0 for value in bed_size):
        raise ValueError('3MF bed width and depth must be finite and positive')
    if excluded_corner is not None and (len(excluded_corner) != 2 or
            not all(math.isfinite(v) and 0 < v < limit for v, limit in zip(excluded_corner, bed_size))):
        raise ValueError('Excluded corner must fit inside the bed')
    ET.register_namespace('', CORE)
    model = ET.Element(tag('model'), {'unit': 'millimeter', '{http://www.w3.org/XML/1998/namespace}lang': 'en-US'})
    # Bambu gates project-setting import on this compatibility marker.
    ET.SubElement(model, tag('metadata'), {'name': 'Application'}).text = 'BambuStudio-02.05.01.52'
    ET.SubElement(model, tag('metadata'), {'name': 'Description'}).text = (
        'Generated by HockeyMON model tools; verify material profiles before slicing.' if bambu_printer_model
        else 'Generated by HockeyMON model tools; select printer and material before slicing.')
    ET.SubElement(model, tag('metadata'), {'name': 'BambuStudio:3mfVersion'}).text = '1'
    ET.SubElement(model, tag('metadata'), {'name': 'Title'}).text = title
    resources = ET.SubElement(model, tag('resources'))
    build = ET.SubElement(model, tag('build'))
    settings = ET.Element('config')
    if plates is None:
        plates = [PrintPlate(p.stem.removeprefix('hockeymom_cam_case_').replace('_', ' '),
                             ((p.stem,),)) for p in stl_paths]
    names = [name for plate in plates for row in plate.rows for name in row]
    if sorted(names) != sorted(p.stem for p in stl_paths):
        raise ValueError('Each printable part must appear exactly once in the plate layout')
    columns = math.ceil(math.sqrt(len(plates)))
    manifest = []
    dimensions, bounds_by_name, items = {}, {}, {}
    for index, source in enumerate(stl_paths):
        object_id = str(index + 1)
        vertices, faces = stl_payload(source)
        bounds = [(min(v[a] for v in vertices), max(v[a] for v in vertices)) for a in range(3)]
        spans = [high-low for low, high in bounds]
        if any(span > limit + 0.001 for span,limit in zip(spans[:2],bed_size)):
            raise ValueError(f'{source.name} exceeds {bed_size[0]:g} x {bed_size[1]:g} mm plate: {spans}')
        if abs(bounds[2][0]) > 0.001:
            raise ValueError(f'{source.name} must rest on Z=0 before packaging')
        name = source.stem.removeprefix('hockeymom_cam_case_').replace('_', ' ')
        obj = ET.SubElement(resources, tag('object'), {'id': object_id, 'type': 'model', 'name': name})
        mesh = ET.SubElement(obj, tag('mesh'))
        vertex_node = ET.SubElement(mesh, tag('vertices'))
        for vertex in vertices:
            ET.SubElement(vertex_node, tag('vertex'), {axis: format(value, '.9g') for axis, value in zip(('x','y','z'), vertex)})
        triangle_node = ET.SubElement(mesh, tag('triangles'))
        for face in faces:
            ET.SubElement(triangle_node, tag('triangle'), {key: str(value) for key, value in zip(('v1','v2','v3'), face)})
        dimensions[source.stem] = spans
        bounds_by_name[source.stem] = bounds
        items[source.stem] = ET.SubElement(build, tag('item'), {'objectid': object_id, 'printable': '1'})
        extruder = '2' if source.stem in flexible else '1'
        config_obj = ET.SubElement(settings, 'object', {'id': object_id})
        metadata(config_obj, 'name', name)
        metadata(config_obj, 'extruder', extruder)
        part = ET.SubElement(config_obj, 'part', {'id': object_id, 'subtype': 'normal_part'})
        metadata(part, 'name', name)
        metadata(part, 'source_file', source.name)
        metadata(part, 'extruder', extruder)
        manifest.append({'source': source.name, 'object_id': index+1, 'dimensions_mm': spans})
    for index, layout in enumerate(plates):
        if len({name in flexible for row in layout.rows for name in row}) > 1:
            raise ValueError(f'Mixed materials on {layout.name}')
        origin = ((index % columns)*bed_size[0]*1.2, -(index//columns)*bed_size[1]*1.2)
        plate = ET.SubElement(settings, 'plate')
        metadata(plate, 'plater_id', index+1)
        metadata(plate, 'plater_name', layout.name)
        metadata(plate, 'locked', 'false')
        for name, center in plate_centers(layout, dimensions, bed_size):
            item = items[name]
            object_id = int(item.get('objectid'))
            bounds = bounds_by_name[name]
            if excluded_corner and all(center[a] - dimensions[name][a] / 2 < excluded_corner[a] for a in range(2)):
                raise ValueError(f'{name} overlaps the excluded corner on {layout.name}')
            x, y = [origin[a]+center[a]-sum(bounds[a])/2 for a in range(2)]
            item.set('transform', f'1 0 0 0 1 0 0 0 1 {x:.9g} {y:.9g} 0')
            instance = ET.SubElement(plate, 'model_instance')
            for key, value in (('object_id',object_id),('instance_id',0),('identify_id',object_id)):
                metadata(instance, key, value)
            manifest[object_id-1].update(plate=index+1, plate_origin=origin)
    next_id = len(stl_paths) + 1
    for record, source in zip(manifest, stl_paths):
        attachments = inlays.get(source.stem, ())
        if not attachments:
            continue
        parent_id = str(record['object_id'])
        parent = resources.find(f"{tag('object')}[@id='{parent_id}']")
        config_obj = settings.find(f"object[@id='{parent_id}']")
        mesh = parent.find(tag('mesh'))
        parent.remove(mesh)
        shell_id = str(next_id)
        next_id += 1
        shell = ET.SubElement(resources, tag('object'),
                              {'id': shell_id, 'type': 'model', 'name': parent.get('name')})
        shell.append(mesh)
        config_obj.find('part').set('id', shell_id)
        components = ET.SubElement(parent, tag('components'))
        ET.SubElement(components, tag('component'), {'objectid': shell_id})
        record['inlays'] = []
        for inlay_path, extruder in attachments:
            inlay_path = Path(inlay_path)
            if not isinstance(extruder, int) or extruder < 1:
                raise ValueError('Inlay extruder must be a positive integer')
            vertices, faces = stl_payload(inlay_path)
            bounds = bounds_by_name[source.stem]
            if abs(min(v[2] for v in vertices)) > 0.001 or any(
                min(v[a] for v in vertices) < bounds[a][0] - 0.001 or
                max(v[a] for v in vertices) > bounds[a][1] + 0.001 for a in range(3)
            ):
                raise ValueError(f'Inlay must rest on bed within parent bounds: {inlay_path}')
            inlay_id = str(next_id)
            next_id += 1
            obj = ET.SubElement(resources, tag('object'),
                                {'id': inlay_id, 'type': 'model', 'name': inlay_path.stem})
            mesh = ET.SubElement(obj, tag('mesh'))
            vn = ET.SubElement(mesh, tag('vertices'))
            for vertex in vertices:
                ET.SubElement(vn, tag('vertex'), {a: format(v, '.9g') for a, v in zip(('x','y','z'), vertex)})
            tn = ET.SubElement(mesh, tag('triangles'))
            for face in faces:
                ET.SubElement(tn, tag('triangle'), {a: str(v) for a, v in zip(('v1','v2','v3'), face)})
            ET.SubElement(components, tag('component'), {'objectid': inlay_id})
            part = ET.SubElement(config_obj, 'part', {'id': inlay_id, 'subtype': 'normal_part'})
            for key, value in (('name', inlay_path.stem.replace('_', ' ')),
                               ('source_file', inlay_path.name), ('extruder', extruder)):
                metadata(part, key, value)
            record['inlays'].append({'source': inlay_path.name, 'object_id': int(inlay_id), 'extruder': extruder})
        # 3MF resources must be defined before another object references them.
        # Keep the stable build/object IDs but place the compound after its meshes.
        resources.remove(parent)
        resources.append(parent)
    ET.SubElement(settings, 'assemble')
    types = ET.Element('Types', {'xmlns': CONTENT})
    for extension, content_type in (('rels','application/vnd.openxmlformats-package.relationships+xml'),('model','application/vnd.ms-package.3dmanufacturing-3dmodel+xml'),('config','application/octet-stream'),('json','application/json')):
        ET.SubElement(types, 'Default', {'Extension': extension, 'ContentType': content_type})
    relationships = ET.Element('Relationships', {'xmlns': REL})
    ET.SubElement(relationships, 'Relationship', {'Target':'/3D/3dmodel.model', 'Id':'rel-1', 'Type':MODEL_REL})
    project_settings = {
        # One process slot, one unassigned filament slot, and one printer slot.
        # Bambu's preset conversion indexes these arrays even without presets.
        'different_settings_to_system': [''] * 3, 'inherits_group': [''] * 3,
        'filament_settings_id': [''], 'filament_ids': [''],
        'filament_colour': ['#225978'], 'filament_type': [''],
        'filament_is_support': ['0'], 'flush_multiplier': ['1'],
        'flush_volumes_matrix': ['0'],
        'print_settings_id': '', 'printer_settings_id': '',
        'nozzle_diameter': ['0.4'], 'printable_height': '250',
        'printable_area': ['0x0',f'{bed_size[0]:g}x0',f'{bed_size[0]:g}x{bed_size[1]:g}',f'0x{bed_size[1]:g}'], 'bed_exclude_area': []}
    if bambu_printer_model:
        diameter = project_settings['nozzle_diameter'][0]
        project_settings.update(printer_model=bambu_printer_model, printer_variant=diameter,
                                printer_settings_id=f'{bambu_printer_model} {diameter} nozzle')
    if excluded_corner:
        x, y = excluded_corner
        project_settings['bed_exclude_area'] = ['0x0', f'{x:g}x0', f'{x:g}x{y:g}', f'0x{y:g}']
    if flexible:
        project_settings.update({
            'different_settings_to_system': [''] * 4, 'inherits_group': [''] * 4,
            'filament_settings_id': ['', ''], 'filament_ids': ['', ''],
            'filament_colour': ['#225978', '#C46A38'], 'filament_type': ['PETG', 'TPU'],
            'filament_is_support': ['0', '0'],
            # Studio expects one purge matrix per physical nozzle.
            'flush_volumes_matrix': ['0'] * 4,
        })
        if bambu_printer_model:
            # Studio uses the diameter count to unpack the filament presets.
            # Describe both slots on the same standard-flow extruder.
            project_settings.update({
                'filament_settings_id': ['Generic PETG', 'Generic TPU'],
                'filament_ids': ['GFG99', 'GFU99'], 'filament_diameter': ['1.75', '1.75'],
                'filament_self_index': ['1', '2'],
                'filament_extruder_variant': ['Direct Drive Standard'] * 2,
            })
    # Allocate any additional inlay filament slots before a caller overlays
    # its full printer profile. Unassigned slots still need valid array sizes.
    slots = max([len(project_settings['filament_colour'])] +
                [slot for parts in inlays.values() for _, slot in parts])
    for key in ('filament_settings_id', 'filament_ids', 'filament_colour', 'filament_type',
                'filament_is_support', 'filament_diameter', 'filament_self_index',
                'filament_extruder_variant'):
        if key in project_settings:
            values = project_settings[key]
            project_settings[key] = values + [values[0]] * (slots - len(values))
    project_settings['different_settings_to_system'] = [''] * (slots + 2)
    project_settings['inherits_group'] = [''] * (slots + 2)
    project_settings['flush_volumes_matrix'] = ['0'] * (slots * slots)
    members = {'[Content_Types].xml': xml_bytes(types), '_rels/.rels': xml_bytes(relationships), '3D/3dmodel.model': xml_bytes(model), 'Metadata/model_settings.config': xml_bytes(settings), 'Metadata/project_settings.config': json.dumps(project_settings).encode(), MANIFEST: json.dumps({'bed_size_mm': bed_size, 'parts': manifest}, indent=2).encode()}
    with tempfile.NamedTemporaryFile(dir=path.parent, prefix='.'+path.name, delete=False) as stream:
        temporary = Path(stream.name)
    try:
        with zipfile.ZipFile(temporary, 'w', compression=zipfile.ZIP_DEFLATED) as archive:
            for name, data in members.items():
                info = zipfile.ZipInfo(name, date_time=(1980,1,1,0,0,0))
                info.compress_type = zipfile.ZIP_DEFLATED
                archive.writestr(info, data)
        validate_print_project(temporary, stl_paths, plates=plates, inlays=inlays)
        temporary.replace(path)
    finally:
        temporary.unlink(missing_ok=True)
    print(f'EXPORTED_3MF {path} parts={len(stl_paths)} plates={len(plates)} bed={bed_size[0]:g}x{bed_size[1]:g}mm')
    return path


def validate_print_project(path, stl_paths, *, plates=None, inlays=None):
    """Read back package, compare each STL mesh and check placed bed bounds."""
    inlays = inlays or {}
    with zipfile.ZipFile(path) as archive:
        if archive.testzip():
            raise ValueError('Corrupt 3MF archive')
        if MANIFEST not in archive.namelist():
            raise ValueError(f'{path} was not written by this exporter; a slicer has probably saved over it. '
                             'Rename that save to keep it, then regenerate the project.')
        model = ET.fromstring(archive.read('3D/3dmodel.model'))
        manifest = json.loads(archive.read(MANIFEST))
        config = ET.fromstring(archive.read('Metadata/model_settings.config'))
    assert model.get('unit') == 'millimeter'
    objects = model.find(tag('resources')).findall(tag('object'))
    items = model.find(tag('build')).findall(tag('item'))
    beds = config.findall('plate')
    extra = sum(1 + len(parts) for parts in inlays.values() if parts)
    assert len(objects) - extra == len(items) == len(stl_paths) == len(manifest['parts'])
    defined = set()
    for obj in objects:
        for component in obj.findall(f"{tag('components')}/{tag('component')}"):
            assert component.get('objectid') in defined, '3MF component referenced before definition'
        defined.add(obj.get('id'))
    by_id = {obj.get('id'): obj for obj in objects}
    assert len(by_id) == len(objects)
    roots = [by_id[item.get('objectid')] for item in items]
    if plates is not None:
        assert len(beds) == len(plates)
    membership = {}
    columns = math.ceil(math.sqrt(len(beds)))
    bed_size = manifest['bed_size_mm']
    for index, bed in enumerate(beds, 1):
        assert bed.find("metadata[@key='plater_id']").get('value') == str(index)
        instances = bed.findall('model_instance')
        assert instances
        assigned = []
        for instance in instances:
            values = {m.get('key'): m.get('value') for m in instance.findall('metadata')}
            object_id = int(values['object_id'])
            assert values['instance_id'] == '0' and 1 <= object_id <= len(items) and object_id not in membership
            membership[object_id] = index
            assigned.append(Path(stl_paths[object_id-1]).stem)
        if plates is not None:
            assert bed.find("metadata[@key='plater_name']").get('value') == plates[index-1].name
            assert assigned == [name for row in plates[index-1].rows for name in row]
    assert len(membership) == len(items)
    footprints = [[] for _ in beds]
    for index, (obj, item, source, record) in enumerate(zip(roots, items, stl_paths, manifest['parts']), 1):
        assert obj.get('id') == item.get('objectid') == str(index)
        bed = membership[index]-1
        assert record['source'] == Path(source).name and record['plate'] == bed+1 and record['object_id'] == index
        origin = [(bed % columns)*bed_size[0]*1.2, -(bed//columns)*bed_size[1]*1.2]
        assert record['plate_origin'] == origin
        expected_vertices, expected_faces = stl_payload(source)
        attachments = inlays.get(Path(source).stem, ())
        if attachments:
            components = obj.find(tag('components')).findall(tag('component'))
            assert len(components) == 1 + len(attachments)
            assert all(c.get('transform') is None for c in components)
            mesh = by_id[components[0].get('objectid')].find(tag('mesh'))
            records = record['inlays']
            assert len(records) == len(attachments)
            config_obj = config.find(f"object[@id='{index}']")
            assert len(config_obj.findall('part')) == len(components)
            assert config_obj.find('part').get('id') == components[0].get('objectid')
            for component, (inlay_path, extruder), entry in zip(components[1:], attachments, records):
                inlay_id = component.get('objectid')
                assert entry == {'source': Path(inlay_path).name, 'object_id': int(inlay_id), 'extruder': extruder}
                part = config_obj.find(f"part[@id='{inlay_id}']")
                assert part.find("metadata[@key='extruder']").get('value') == str(extruder)
                im = by_id[inlay_id].find(tag('mesh'))
                iv = [tuple(float(v.get(a)) for a in ('x','y','z')) for v in im.find(tag('vertices'))]
                it = [tuple(int(f.get(a)) for a in ('v1','v2','v3')) for f in im.find(tag('triangles'))]
                ev, ef = stl_payload(inlay_path)
                assert it == ef and len(iv) == len(ev)
                assert all(abs(a-b) < 0.000001 for v,w in zip(iv,ev) for a,b in zip(v,w))
                assert abs(min(v[2] for v in iv)) < 0.001
                assert all(min(v[a] for v in iv) >= min(v[a] for v in expected_vertices)-0.001 and
                           max(v[a] for v in iv) <= max(v[a] for v in expected_vertices)+0.001 for a in range(3))
        else:
            assert not record.get('inlays')
            mesh = obj.find(tag('mesh'))
        vertices = [tuple(float(v.get(a)) for a in ('x','y','z')) for v in mesh.find(tag('vertices'))]
        faces = [tuple(int(f.get(a)) for a in ('v1','v2','v3')) for f in mesh.find(tag('triangles'))]
        assert faces == expected_faces and len(vertices) == len(expected_vertices)
        assert all(abs(a-b)<0.000001 for v,w in zip(vertices,expected_vertices) for a,b in zip(v,w))
        transform = list(map(float, item.get('transform').split()))
        assert transform[:9] == [1,0,0,0,1,0,0,0,1] and transform[11] == 0
        footprint = []
        for axis in range(2):
            low = min(v[axis] for v in vertices)+transform[9+axis]-origin[axis]
            high = max(v[axis] for v in vertices)+transform[9+axis]-origin[axis]
            assert low >= -0.001 and high <= bed_size[axis]+0.001
            footprint.append((low, high))
        gap = plates[bed].gap_mm if plates is not None else 0
        for other in footprints[bed]:
            separations = [max(low - other_high, other_low - high)
                           for (low, high), (other_low, other_high) in zip(footprint, other)]
            assert max(separations) >= gap - 0.001, f'Insufficient part spacing near {source}'
        footprints[bed].append(footprint)
        assert abs(min(v[2] for v in vertices)) < 0.001
