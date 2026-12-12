"""Exercise 3MF placement and reject unsafe or incomplete STL inputs."""
from pathlib import Path
import json
import shutil
import subprocess
import struct
import tempfile
import unittest
import xml.etree.ElementTree as ET
import zipfile

from print_3mf import (MANIFEST, PrintPlate, export_print_project, is_slicer_save,
                       tag, validate_print_project)


def write_tetra(path, width=20, depth=10, z=0):
    points = ((-width/2,-depth/2,z),(width/2,-depth/2,z),(0,depth/2,z),(0,0,z+15))
    faces = ((0,2,1),(0,1,3),(1,2,3),(2,0,3))
    data = bytearray(80) + struct.pack('<I',len(faces))
    for face in faces:
        data.extend(struct.pack('<12fH',0,0,0,*(v for i in face for v in points[i]),0))
    path.write_bytes(data)
    return path


class PrintProjectTests(unittest.TestCase):
    def test_grouped_rows_and_materials(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            parts = [write_tetra(root/f'{name}.stl') for name in ('a', 'b', 'c', 'boot')]
            plates = (PrintPlate('Rigid', (('c',), ('b', 'a')), 12),
                      PrintPlate('Flexible', (('boot',),)))
            path = export_print_project(root/'grouped.3mf', parts, tpu_parts=['boot'], plates=plates)
            with zipfile.ZipFile(path) as archive:
                config = json.loads(archive.read('Metadata/project_settings.config'))
                self.assertEqual(config['printer_settings_id'], '')
                self.assertNotIn('printer_model', config)
                self.assertEqual(config['flush_multiplier'], ['1'])
                self.assertEqual(len(config['flush_volumes_matrix']), len(config['filament_colour']) ** 2)
                model = ET.fromstring(archive.read('3D/3dmodel.model'))
                items = model.find(tag('build')).findall(tag('item'))
                centers = [list(map(float, item.get('transform').split()))[9:11] for item in items]
                self.assertEqual(centers, [[141,138.5],[109,138.5],[125,116.5],[425,127.5]])
            original = path.read_bytes()
            for bad_layout in (
                (PrintPlate('Missing', (('a','b'),)), plates[1]),
                (PrintPlate('Duplicate', (('a','a','b','c'),)), plates[1]),
                (PrintPlate('Oversize row', plates[0].rows, 220), plates[1]),
                (PrintPlate('Mixed', (('c','boot'), ('a','b')), 12),),
            ):
                with self.assertRaises(ValueError):
                    export_print_project(path, parts, tpu_parts=['boot'], plates=bad_layout)
                self.assertEqual(path.read_bytes(), original)

    def test_flush_inlay_keeps_parent_coordinates(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            shell = write_tetra(root / 'lid.stl', 80, 60)
            inlay = write_tetra(root / 'logo.stl', 30, 20)
            attachments = {'lid': ((inlay, 3),)}
            project = export_print_project(root / 'inlay.3mf', [shell], inlays=attachments)
            validate_print_project(project, [shell], inlays=attachments)
            with zipfile.ZipFile(project) as archive:
                members = {name: archive.read(name) for name in archive.namelist()}
            profile = json.loads(members['Metadata/project_settings.config'])
            self.assertEqual(len(profile['filament_colour']), 3)
            self.assertEqual(len(profile['flush_volumes_matrix']), 9)
            model = ET.fromstring(members['3D/3dmodel.model'])
            objects = model.find(tag('resources')).findall(tag('object'))
            parent_id = model.find(tag('build')).find(tag('item')).get('objectid')
            parent = next(obj for obj in objects if obj.get('id') == parent_id)
            components = parent.find(tag('components'))
            preceding = {obj.get('id') for obj in objects[:objects.index(parent)]}
            self.assertTrue(all(c.get('objectid') in preceding for c in components))
            self.assertEqual(len(components), 2)
            components[1].set('transform', '1 0 0 0 1 0 0 0 1 5 0 0')
            members['3D/3dmodel.model'] = ET.tostring(model)
            with zipfile.ZipFile(project, 'w') as archive:
                for name, data in members.items():
                    archive.writestr(name, data)
            with self.assertRaises(AssertionError):
                validate_print_project(project, [shell], inlays=attachments)
            write_tetra(inlay, 90, 20)
            with self.assertRaisesRegex(ValueError, 'within parent bounds'):
                export_print_project(project, [shell], inlays=attachments)

    @unittest.skipUnless(shutil.which('prusa-slicer'), 'PrusaSlicer CLI not installed')
    def test_prusa_imports_compound_inlay(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            shell = write_tetra(root / 'lid.stl', 80, 60)
            inlay = write_tetra(root / 'logo.stl', 30, 20)
            project = export_print_project(root / 'inlay.3mf', [shell],
                                           inlays={'lid': ((inlay, 3),)})
            result = subprocess.run([shutil.which('prusa-slicer'), '--info', str(project)],
                                    cwd=root, capture_output=True, text=True, timeout=90)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_explicit_parts_on_separate_beds(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            parts = [write_tetra(root/f'part_{i}.stl',width=249.9 if i==0 else 20,depth=254.9 if i==0 else 10) for i in range(5)]
            write_tetra(root/'stale_reference.stl')
            project = export_print_project(root/'print.3mf',parts)
            validate_print_project(project,parts)
            with zipfile.ZipFile(project) as archive:
                model = ET.fromstring(archive.read('3D/3dmodel.model'))
                items = model.find(tag('build')).findall(tag('item'))
                assert len(items) == 5
                translations = [list(map(float,item.get('transform').split()))[9:] for item in items]
                assert translations == [[125,127.5,0],[425,127.5,0],[725,127.5,0],[125,-178.5,0],[425,-178.5,0]]
                assert b'stale_reference' not in archive.read('Metadata/print_manifest.json')

    @unittest.skipUnless(shutil.which('bambu-studio'), 'Bambu Studio CLI not installed')
    def test_bambu_preserves_plate_layout(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            parts = [write_tetra(root/f'part_{i}.stl',width=249.9 if i==0 else 20,depth=254.9 if i==0 else 10) for i in range(5)]
            project = export_print_project(root/'print.3mf',parts)
            output = root/'roundtrip.3mf'
            result = subprocess.run([shutil.which('bambu-studio'),'--arrange','0','--orient','0',
                                     '--export-3mf',str(output),str(project)],
                                    cwd=root,capture_output=True,text=True,timeout=90)
            self.assertEqual(result.returncode,0,result.stdout+result.stderr)
            self.assertTrue(is_slicer_save(output))
            with zipfile.ZipFile(output) as archive:
                settings = json.loads(archive.read('Metadata/project_settings.config'))
                config = ET.fromstring(archive.read('Metadata/model_settings.config'))
                self.assertEqual(settings['printable_area'],['0x0','250x0','250x255','0x255'])
                self.assertEqual(len(config.findall('object')),5)
                self.assertEqual([len(p.findall('model_instance')) for p in config.findall('plate')],[1]*5)
                names = [{m.get('key'):m.get('value') for m in p.findall('metadata')}['plater_name']
                         for p in config.findall('plate')]
                self.assertEqual(names,[f'part {i}' for i in range(5)])

    def test_excluded_corner_rejects_overlapping_footprint(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            part = write_tetra(root/'wide.stl', width=245, depth=220)
            with self.assertRaisesRegex(ValueError, 'overlaps the excluded corner'):
                export_print_project(root/'test.3mf', [part], bed_size=(256, 256),
                                     bambu_printer_model='Bambu Lab P1S', excluded_corner=(18, 28))

    def test_invalid_input_preserves_previous_project(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            project = root/'print.3mf'
            project.write_bytes(b'previous project')
            valid = write_tetra(root/'valid.stl')
            for parts in ([],[valid,valid],[write_tetra(root/'oversize.stl',250.1)],
                          [write_tetra(root/'too_deep.stl',depth=255.1)],
                          [write_tetra(root/'floating.stl',z=0.1)]):
                with self.assertRaises(ValueError):
                    export_print_project(project,parts)
                self.assertEqual(project.read_bytes(),b'previous project')
            valid.write_bytes(valid.read_bytes()[:-1])
            with self.assertRaisesRegex(ValueError,'Invalid binary STL'):
                export_print_project(project,[valid])

    def test_slicer_save_is_reported_and_overwritten(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            parts = [write_tetra(root/'part.stl')]
            project = export_print_project(root/'print.3mf', parts)
            self.assertFalse(is_slicer_save(project))
            self.assertFalse(is_slicer_save(root/'missing.3mf'))
            self.assertIn(f'grep -qsF {MANIFEST} ', Path(__file__).parents[1].joinpath('Makefile').read_text())
            self.assertTrue(project.is_file())
            # Slicers rebuild the package when they save and keep only their own members.
            with zipfile.ZipFile(project) as archive:
                members = {name: archive.read(name) for name in archive.namelist() if name != MANIFEST}
            with zipfile.ZipFile(project, 'w') as archive:
                for name, data in members.items():
                    archive.writestr(name, data)
            self.assertTrue(is_slicer_save(project))
            with self.assertRaisesRegex(ValueError, 'slicer has probably saved over it'):
                validate_print_project(project, parts)
            export_print_project(project, parts)
            validate_print_project(project, parts)
            self.assertFalse(is_slicer_save(project))
            self.assertEqual(list(root.glob('*.3mf')), [project])
            project.write_bytes(b'interrupted save')
            self.assertTrue(is_slicer_save(project))
            export_print_project(project, parts)
            validate_print_project(project, parts)
            self.assertEqual(list(root.glob('*.3mf')), [project])


if __name__ == '__main__':
    unittest.main()
