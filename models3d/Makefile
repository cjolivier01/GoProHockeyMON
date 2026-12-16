# GNU Make 4.3 or newer is required for the grouped targets used below.
REQUIRED_GNU_MAKE_MAJOR := 4
REQUIRED_GNU_MAKE_MINOR := 3
DETECTED_GNU_MAKE_VERSION_WORDS := $(subst ., ,$(MAKE_VERSION))
DETECTED_GNU_MAKE_MAJOR := $(word 1,$(DETECTED_GNU_MAKE_VERSION_WORDS))
DETECTED_GNU_MAKE_MINOR := $(word 2,$(DETECTED_GNU_MAKE_VERSION_WORDS))
SUPPORTED_GNU_MAKE_VERSION := $(shell \
	if [ "$(DETECTED_GNU_MAKE_MAJOR)" -gt "$(REQUIRED_GNU_MAKE_MAJOR)" ] || \
		{ [ "$(DETECTED_GNU_MAKE_MAJOR)" -eq "$(REQUIRED_GNU_MAKE_MAJOR)" ] && \
		[ "$(DETECTED_GNU_MAKE_MINOR)" -ge "$(REQUIRED_GNU_MAKE_MINOR)" ]; }; then \
		printf '%s' yes; \
	fi)
ifeq ($(SUPPORTED_GNU_MAKE_VERSION),)
$(error GNU Make 4.3 or newer is required; detected $(MAKE_VERSION). On macOS, install a current GNU Make and run this file with gmake)
endif

PDF_PYTHON ?= $(shell command -v python 2>/dev/null || command -v python3 2>/dev/null || printf '%s' python3)
# Resolve once on the first recipe that uses Blender. Keep relative executable
# paths anchored here even for recipes that run in a model's subdirectory.
MODEL_BLENDER = $(eval MODEL_BLENDER := $$(shell $$(PDF_PYTHON) common/blender_executable.py "$$(BLENDER)"))$(or $(MODEL_BLENDER),$(error Could not resolve Blender with $(PDF_PYTHON)))
BLENDER_FLAGS ?= --background --factory-startup
RUN_BLENDER = "$(MODEL_BLENDER)" $(BLENDER_FLAGS) --python-exit-code 1

COMMON_DIR := common
DUAL_FAN_DIR := dual-fan
FAN_CASE_DIR := fan-case
FAN_SILENCER_DIR := fan-silencer
FLAT_FAN_COVER_DIR := flat-fan-cover
HOCKEYMON_CAMERA_CASE_DIR := hockeymon-camera-case
HOCKEYMON_SMALL_CAMERA_CASE_DIR := hockeymon-small-camera-case
HOCKEYMON_SPORTS_DIR := hockeymon-sports-camera
HOCKEYMON_SPORTS_GENERATED := $(HOCKEYMON_SPORTS_DIR)/generated
HOCKEYMON_SPORTS_SOURCE := $(HOCKEYMON_SPORTS_DIR)/hockeymon_sports_camera_blender.py
HOCKEYMON_SPORTS_PARTS := base middle_band lid lid_logo_inlay access_hatch io_plate yaw_turntable yaw_retainer idler_cap front_knob fixed_camera_carrier adjustable_camera_carrier fixed_lens_housing adjustable_lens_housing fixed_tpu_boot adjustable_tpu_boot worm_shaft_reference pinion_shaft
HOCKEYMON_SPORTS_3MF := $(HOCKEYMON_SPORTS_GENERATED)/hockeymon_sports_camera.3mf
HOCKEYMON_SPORTS_SCENE := $(HOCKEYMON_SPORTS_GENERATED)/hockeymon_sports_camera.blend
HOCKEYMON_SPORTS_DRIVE_REFS := $(addprefix $(HOCKEYMON_SPORTS_GENERATED)/,purchased_worm_reference.stl purchased_worm_wheel_reference.stl purchased_drive_fit_references.3mf)
HOCKEYMON_SPORTS_PRINTS := $(addprefix $(HOCKEYMON_SPORTS_GENERATED)/,$(addsuffix .stl,$(HOCKEYMON_SPORTS_PARTS))) $(HOCKEYMON_SPORTS_3MF) $(HOCKEYMON_SPORTS_DRIVE_REFS) $(HOCKEYMON_SPORTS_SCENE) $(HOCKEYMON_SPORTS_GENERATED)/camera_coverage.svg
HOCKEYMON_SPORTS_ASSEMBLY_RENDERS := $(addprefix $(HOCKEYMON_SPORTS_GENERATED)/,shaft_base_joint.png shaft_base_groove.png camera_assembly.png camera_rear.png assembly_closed.png lid_branding.png assembly_open.png rear_io.png left_cartridge.png drive_spindle.png drive_mesh.png lens_boot.png bottom_intake.png band_vents.png carrier_access.png yaw_retention.png shell_channels.png)
HOCKEYMON_SPORTS_PLATE_OVERVIEW := $(addprefix $(HOCKEYMON_SPORTS_GENERATED)/,plate_overview.png drive_reference_plate.png)
HORN_DIR := horn
MISSION1_DUMMY_DIR := mission1-dummy
MISSION1_FIELD_CASE_DIR := mission1-field-case
WRAPPING_FAN_COVER_DIR := wrapping-fan-cover

FAN_PRESET_SOURCE := $(COMMON_DIR)/fan_size_presets.py
FAN_REFERENCE_SOURCE := $(COMMON_DIR)/thingiverse_5177333_fan_intake_mk4_reference.py
DUAL_FAN_SOURCE := $(DUAL_FAN_DIR)/dual_fan_parametric_blender.py
DUAL_FAN_PDF_SOURCE := $(DUAL_FAN_DIR)/generate_dual_fan_config_dimension_pdf.py
FAN_CASE_SOURCE := $(FAN_CASE_DIR)/gopro_fan_case_parametric_blender.py
FAN_CASE_PDF_SOURCE := $(FAN_CASE_DIR)/generate_fan_case_config_dimension_pdf.py
FAN_SILENCER_SOURCE := $(FAN_SILENCER_DIR)/gopro_fan_silencer_parametric_blender.py
FLAT_FAN_COVER_SOURCE := $(FLAT_FAN_COVER_DIR)/flat-fan-cover.py
HOCKEYMON_CAMERA_CASE_SOURCE := $(HOCKEYMON_CAMERA_CASE_DIR)/hockeymom_cam_case_blender.py
HOCKEYMON_CAMERA_CASE_PDF_SOURCE := $(HOCKEYMON_CAMERA_CASE_DIR)/generate_hockeymom_cam_case_dimension_pdf.py
HOCKEYMON_SMALL_CAMERA_CASE_SOURCE := $(HOCKEYMON_SMALL_CAMERA_CASE_DIR)/hockeymon_small_camera_case_blender.py
HOCKEYMON_SMALL_CAMERA_CASE_PDF_SOURCE := $(HOCKEYMON_SMALL_CAMERA_CASE_DIR)/generate_hockeymon_small_camera_case_dimension_pdf.py
HORN_SOURCE := $(HORN_DIR)/horn_parametric_blender.py
HORN_RENDER_SOURCE := $(HORN_DIR)/render_horn_previews.py
MISSION1_DUMMY_SOURCE := $(MISSION1_DUMMY_DIR)/gopro_mission1_dummy_blender.py
MISSION1_FIELD_CASE_SOURCE := $(MISSION1_FIELD_CASE_DIR)/mission1_field_case_blender.py
MISSION1_DUAL_FAN_LOADOUT_SOURCE := $(MISSION1_FIELD_CASE_DIR)/mission1_dual_fan_loadout.py
MISSION1_LENS_CAP_SOURCE := $(MISSION1_FIELD_CASE_DIR)/mission1_lens_cap.py
MISSION1_FIELD_CASE_PDF_SOURCE := $(MISSION1_FIELD_CASE_DIR)/generate_mission1_field_case_config_dimension_pdf.py
MISSION1_FIELD_CASE_SCENE_CHECK_SOURCE := $(MISSION1_FIELD_CASE_DIR)/check_mission1_field_case_scene_visibility.py
MISSION1_FIELD_CASE_PLATE_RENDER_SOURCE := $(MISSION1_FIELD_CASE_DIR)/render_3mf_plate_overview.py
WRAPPING_FAN_COVER_SOURCE := $(WRAPPING_FAN_COVER_DIR)/wrapping-fan-cover.py

DIMENSION_PDF := $(HOCKEYMON_CAMERA_CASE_DIR)/hockeymom_cam_case_configuration_dimensions.pdf
SMALL_CAMERA_CASE_DIMENSION_PDF := $(HOCKEYMON_SMALL_CAMERA_CASE_DIR)/hockeymon_small_camera_case_configuration_dimensions.pdf
HOCKEYMOM_CAM_CASE_OBSOLETE_DIMENSION_PDFS := \
	$(HOCKEYMON_CAMERA_CASE_DIR)/hockeymom_3_cam_cover_configuration_dimensions.pdf
HOCKEYMOM_CAM_CASE_OBSOLETE_IMAGES := \
	$(HOCKEYMON_CAMERA_CASE_DIR)/hockeymom_3_cam_cover_original_style.png
FAN_CASE_DIMENSION_PDF := $(FAN_CASE_DIR)/gopro_fan_case_configuration_dimensions.pdf
DUAL_FAN_DIMENSION_PDF := $(DUAL_FAN_DIR)/gopro_dual_fan_configuration_dimensions.pdf
MISSION1_FIELD_CASE_DIMENSION_PDF := $(MISSION1_FIELD_CASE_DIR)/mission1_field_case_configuration_dimensions.pdf

FLAT_FAN_COVER_STLS := $(FLAT_FAN_COVER_DIR)/flat-fan-cover.stl
WRAPPING_FAN_COVER_STLS := $(WRAPPING_FAN_COVER_DIR)/wrapping-fan-cover.stl
HORN_STLS := $(HORN_DIR)/horn_parametric_blender.stl
HORN_RENDERINGS := \
	$(HORN_DIR)/renderings/horn_standard_40_to_40.png \
	$(HORN_DIR)/renderings/horn_standard_40_to_80.png
MISSION1_DUMMY_STLS := $(MISSION1_DUMMY_DIR)/gopro_mission1_dummy_recreated.stl
MISSION1_FIELD_CASE_STLS := \
	$(MISSION1_FIELD_CASE_DIR)/mission1_lens_cap_tpu_for_ams_print_two.stl \
	$(MISSION1_FIELD_CASE_DIR)/mission1_field_case_base.stl \
	$(MISSION1_FIELD_CASE_DIR)/mission1_field_case_lid.stl \
	$(MISSION1_FIELD_CASE_DIR)/mission1_field_case_gasket_tpu.stl \
	$(MISSION1_FIELD_CASE_DIR)/mission1_field_case_pelican_latch_lever_print_two.stl \
	$(MISSION1_FIELD_CASE_DIR)/mission1_field_case_pelican_latch_hook_print_two.stl \
	$(MISSION1_FIELD_CASE_DIR)/mission1_field_case_pivoting_handle_bar.stl \
	$(MISSION1_FIELD_CASE_DIR)/mission1_field_case_hinge_pin.stl \
	$(MISSION1_FIELD_CASE_DIR)/mission1_field_case_lid_logo_orange_inlay.stl
MISSION1_FIELD_CASE_AUXILIARY_STLS := \
	$(MISSION1_FIELD_CASE_DIR)/mission1_field_case_dual_fan_cradle_petg.stl \
	$(MISSION1_FIELD_CASE_DIR)/mission1_field_case_dual_fan_camera_tray_petg.stl \
	$(MISSION1_FIELD_CASE_DIR)/mission1_field_case_lid_tpu_68d_snap.stl \
	$(MISSION1_FIELD_CASE_DIR)/mission1_field_case_tpu_68d_hinge_coupon.stl \
	$(MISSION1_FIELD_CASE_DIR)/mission1_field_case_tpu_lid_latch_station_coupon.stl \
	$(MISSION1_FIELD_CASE_DIR)/mission1_field_case_fan_case_pair_lower_insert_tpu.stl \
	$(MISSION1_FIELD_CASE_DIR)/mission1_field_case_fan_case_pair_lid_pad_tpu.stl \
	$(MISSION1_FIELD_CASE_DIR)/mission1_field_case_accessory_organizer.stl \
	$(MISSION1_FIELD_CASE_DIR)/mission1_field_case_mount_tray.stl \
	$(MISSION1_FIELD_CASE_DIR)/mission1_field_case_fan_case_pair_fan_side_storage_bin_tpu.stl
MISSION1_FIELD_CASE_3MF := $(MISSION1_FIELD_CASE_DIR)/mission1_field_case_ams_project.3mf
MISSION1_FIELD_CASE_PLATE_RENDER := \
	$(MISSION1_FIELD_CASE_DIR)/renderings/mission1_field_case_all_print_plates.png
MISSION1_FIELD_CASE_OUTPUTS := $(MISSION1_FIELD_CASE_STLS) \
	$(MISSION1_FIELD_CASE_AUXILIARY_STLS) $(MISSION1_FIELD_CASE_3MF)
MISSION1_FIELD_CASE_OBSOLETE_STL_NAMES := \
	mission1_field_case_lower_fan_cradle_tpu.stl \
	mission1_field_case_upper_equipment_tray_tpu.stl \
	mission1_field_case_dual_fan_tray_riser_tpu.stl \
	mission1_field_case_dual_fan_storage_spacer_tpu.stl \
	mission1_field_case_remote_retainer_tpu.stl \
	mission1_field_case_lid_retainer_tpu.stl \
	mission1_field_case_fan_case_pair_overhead_carrier_tpu.stl \
	mission1_field_case_lower_insert.stl \
	mission1_field_case_lower_tray_tpu.stl \
	mission1_field_case_latch_print_two.stl \
	mission1_field_case_pelican_latch_print_two.stl \
	mission1_field_case_latch_pin_print_two.stl \
	mission1_field_case_over_center_latch_handle_print_two.stl \
	mission1_field_case_over_center_latch_bail_print_two.stl \
	mission1_field_case_latch_base_pin_print_two.stl \
	mission1_field_case_latch_link_pin_print_two.stl \
	mission1_field_case_exact_pelican_latch_print_two.stl \
	mission1_field_case_lid_title_inlay.stl \
	mission1_field_case_lid_subtitle_inlay.stl \
	mission1_field_case_lid_logo_white_inlay.stl \
	mission1_field_case_lid_logo_dark_blue_inlay.stl \
	mission1_field_case_lid_logo_blue_inlay.stl \
	mission1_field_case_lid_logo_cyan_inlay.stl
MISSION1_FIELD_CASE_OBSOLETE_STLS := $(addprefix $(MISSION1_FIELD_CASE_DIR)/,$(MISSION1_FIELD_CASE_OBSOLETE_STL_NAMES))
DUAL_FAN_HOLDER_STL := $(DUAL_FAN_DIR)/gopro_dual_fan_parametric.stl
DUAL_FAN_ADAPTER_STL_NAMES := $(shell $(PDF_PYTHON) -c "import ast; tree=ast.parse(open('$(DUAL_FAN_SOURCE)', encoding='utf-8').read()); names={'GOPRO_ADAPTER_PRONG_COUNTS','GOPRO_ADAPTER_PRONG_COUNT','EXPORT_ADAPTER_STL_PATHS','EXPORT_ADAPTER_STL_PATH'}; values={target.id:ast.literal_eval(node.value) for node in tree.body if isinstance(node,(ast.Assign,ast.AnnAssign)) for target in ([node.target] if isinstance(node,ast.AnnAssign) else node.targets) if isinstance(target,ast.Name) and target.id in names}; legacy_count=values['GOPRO_ADAPTER_PRONG_COUNT']; counts=(legacy_count,) if legacy_count is not None else values['GOPRO_ADAPTER_PRONG_COUNTS']; paths=dict(values['EXPORT_ADAPTER_STL_PATHS']); legacy_path=values['EXPORT_ADAPTER_STL_PATH']; paths[counts[0]]=(legacy_path or 'gopro_dual_fan_adapter.stl') if legacy_count is not None else (legacy_path or paths[counts[0]]); print(' '.join(paths[count] for count in counts))")
DUAL_FAN_ADAPTER_STLS := $(addprefix $(DUAL_FAN_DIR)/,$(DUAL_FAN_ADAPTER_STL_NAMES))
DUAL_FAN_KNOWN_ADAPTER_STL_NAMES := \
	gopro_dual_fan_adapter.stl \
	gopro_dual_fan_adapter_2_prong.stl \
	gopro_dual_fan_adapter_3_prong.stl
DUAL_FAN_KNOWN_ADAPTER_STLS := $(addprefix $(DUAL_FAN_DIR)/,$(DUAL_FAN_KNOWN_ADAPTER_STL_NAMES))
DUAL_FAN_STLS := $(DUAL_FAN_HOLDER_STL) $(DUAL_FAN_ADAPTER_STLS)
DUAL_FAN_ALL_STLS := $(sort $(DUAL_FAN_STLS) $(DUAL_FAN_KNOWN_ADAPTER_STLS))
DUAL_FAN_OPTIONAL_STLS := $(foreach size,40 60 80 120,\
	$(DUAL_FAN_DIR)/gopro_single_fan_$(size)mm_airflow_splitter.stl)
DUAL_FAN_BUILD_SENTINEL := $(DUAL_FAN_DIR)/.gopro_dual_fan_build_complete
FAN_SILENCER_SIZE ?= 40
FAN_SILENCER_SUPPORTED_SIZES := 40 60 80 120
ifeq ($(filter $(FAN_SILENCER_SIZE),$(FAN_SILENCER_SUPPORTED_SIZES)),)
$(error FAN_SILENCER_SIZE must be one of: $(FAN_SILENCER_SUPPORTED_SIZES))
endif
FAN_SILENCER_PREFIX := $(FAN_SILENCER_DIR)/gopro_$(FAN_SILENCER_SIZE)mm_fan_silencer
FAN_SILENCER_STLS := $(FAN_SILENCER_PREFIX).stl
FAN_SILENCER_CROSS_SECTION := $(FAN_SILENCER_PREFIX)_cross_section.png
FAN_SILENCER_MOUNTED_VIEW := $(FAN_SILENCER_PREFIX)_mounted_view.png
FAN_SILENCER_SOURCE_DEPS := \
	$(FAN_SILENCER_SOURCE) \
	$(FAN_PRESET_SOURCE) \
	$(FAN_REFERENCE_SOURCE)
ifeq ($(FAN_SILENCER_SIZE),40)
FAN_SILENCER_SOURCE_DEPS += $(FAN_CASE_SOURCE)
endif
FAN_SILENCER_KNOWN_STLS := $(foreach size,$(FAN_SILENCER_SUPPORTED_SIZES),\
	$(FAN_SILENCER_DIR)/gopro_$(size)mm_fan_silencer.stl)
FAN_SILENCER_KNOWN_CROSS_SECTIONS := $(foreach size,$(FAN_SILENCER_SUPPORTED_SIZES),\
	$(FAN_SILENCER_DIR)/gopro_$(size)mm_fan_silencer_cross_section.png)
FAN_SILENCER_KNOWN_MOUNTED_VIEWS := $(foreach size,$(FAN_SILENCER_SUPPORTED_SIZES),\
	$(FAN_SILENCER_DIR)/gopro_$(size)mm_fan_silencer_mounted_view.png)
FAN_SILENCER_OBSOLETE_SUFFIXES := \
	_flange.stl \
	_spacer.stl \
	_curved_baffle.stl \
	_center_baffle.stl \
	_alignment_sleeve.stl
FAN_SILENCER_OBSOLETE_STLS := \
	$(FAN_SILENCER_DIR)/gopro_40mm_fan_silencer_core_half.stl \
	$(foreach size,$(FAN_SILENCER_SUPPORTED_SIZES),\
		$(foreach suffix,$(FAN_SILENCER_OBSOLETE_SUFFIXES),\
			$(FAN_SILENCER_DIR)/gopro_$(size)mm_fan_silencer$(suffix)))
BAFFLE_CARTRIDGE_ENABLED := $(shell $(PDF_PYTHON) -c "import ast; tree=ast.parse(open('$(FAN_CASE_SOURCE)', encoding='utf-8').read()); print(next(ast.literal_eval(node.value) for node in tree.body if isinstance(node, ast.Assign) and any(isinstance(target, ast.Name) and target.id == 'BAFFLE_CARTRIDGE_ENABLED' for target in node.targets)))")
BAFFLE_CARTRIDGE_MATERIAL_MODE := $(shell $(PDF_PYTHON) -c "import ast; tree=ast.parse(open('$(FAN_CASE_SOURCE)', encoding='utf-8').read()); print(next(ast.literal_eval(node.value) for node in tree.body if isinstance(node, ast.Assign) and any(isinstance(target, ast.Name) and target.id == 'BAFFLE_CARTRIDGE_MATERIAL_MODE' for target in node.targets)))")
FAN_CASE_REAR_FAN_ADAPTER_ENABLED := $(shell $(PDF_PYTHON) -c "import ast; tree=ast.parse(open('$(FAN_CASE_SOURCE)', encoding='utf-8').read()); print(next(ast.literal_eval(node.value) for node in tree.body if isinstance(node, ast.Assign) and any(isinstance(target, ast.Name) and target.id == 'REAR_FAN_ADAPTER_ENABLED' for target in node.targets)))")
HOCKEYMOM_FAN_MOUNT_MODE := $(shell $(PDF_PYTHON) -c "import ast; tree=ast.parse(open('$(HOCKEYMON_CAMERA_CASE_SOURCE)', encoding='utf-8').read()); print(next(ast.literal_eval(node.value) for node in tree.body if isinstance(node, ast.Assign) and any(isinstance(target, ast.Name) and target.id == 'FAN_MOUNT_MODE' for target in node.targets)))")
HOCKEYMOM_LID_FAN_COVER_ENABLED := $(shell $(PDF_PYTHON) -c "import ast; tree=ast.parse(open('$(HOCKEYMON_CAMERA_CASE_SOURCE)', encoding='utf-8').read()); print(next(ast.literal_eval(node.value) for node in tree.body if isinstance(node, ast.Assign) and any(isinstance(target, ast.Name) and target.id == 'LID_FAN_COVER_ENABLED' for target in node.targets)))")
HOCKEYMOM_REAR_BATTERY_SLOT_ENABLED := $(shell $(PDF_PYTHON) -c "import ast; tree=ast.parse(open('$(HOCKEYMON_CAMERA_CASE_SOURCE)', encoding='utf-8').read()); print(next(ast.literal_eval(node.value) for node in tree.body if isinstance(node, ast.Assign) and any(isinstance(target, ast.Name) and target.id == 'REAR_BATTERY_SLOT_ENABLED' for target in node.targets)))")
HOCKEYMOM_FAN_ACOUSTIC_ATTENUATOR_ENABLED := $(shell $(PDF_PYTHON) -c "import ast; tree=ast.parse(open('$(HOCKEYMON_CAMERA_CASE_SOURCE)', encoding='utf-8').read()); print(next(ast.literal_eval(node.value) for node in tree.body if isinstance(node, ast.Assign) and any(isinstance(target, ast.Name) and target.id == 'FAN_ACOUSTIC_ATTENUATOR_ENABLED' for target in node.targets)))")
FAN_CASE_CORE_STL_NAMES := \
	gopro_fan_case_parametric.stl \
	gopro_fan_case_back.stl \
	gopro_fan_case_insert.stl \
	gopro_fan_case_button.stl \
	gopro_fan_case_front_retainer.stl \
	gopro_fan_case_rotating_keeper.stl
FAN_CASE_CORE_STLS := $(addprefix $(FAN_CASE_DIR)/,$(FAN_CASE_CORE_STL_NAMES))
FAN_CASE_BAFFLE_BODY_STL_NAMES := \
	gopro_fan_case_baffle_tray.stl \
	gopro_fan_case_baffle_lid.stl
FAN_CASE_BAFFLE_BODY_STLS := $(addprefix $(FAN_CASE_DIR)/,$(FAN_CASE_BAFFLE_BODY_STL_NAMES))
FAN_CASE_BAFFLE_GASKET_STLS := $(FAN_CASE_DIR)/gopro_fan_case_baffle_gasket.stl
FAN_CASE_BAFFLE_STLS := $(FAN_CASE_BAFFLE_BODY_STLS) $(FAN_CASE_BAFFLE_GASKET_STLS)
FAN_CASE_REAR_FAN_ADAPTER_STLS := $(FAN_CASE_DIR)/gopro_fan_case_rear_fan_adapter.stl
ifeq ($(BAFFLE_CARTRIDGE_ENABLED),True)
FAN_CASE_ACTIVE_BAFFLE_STLS := $(FAN_CASE_BAFFLE_BODY_STLS)
ifeq ($(BAFFLE_CARTRIDGE_MATERIAL_MODE),RIGID)
FAN_CASE_ACTIVE_BAFFLE_STLS += $(FAN_CASE_BAFFLE_GASKET_STLS)
endif
endif
ifeq ($(FAN_CASE_REAR_FAN_ADAPTER_ENABLED),True)
FAN_CASE_ACTIVE_REAR_FAN_ADAPTER_STLS := $(FAN_CASE_REAR_FAN_ADAPTER_STLS)
endif
FAN_CASE_STLS := $(FAN_CASE_CORE_STLS) $(FAN_CASE_ACTIVE_BAFFLE_STLS) \
	$(FAN_CASE_ACTIVE_REAR_FAN_ADAPTER_STLS)
FAN_CASE_ALL_STLS := $(FAN_CASE_CORE_STLS) $(FAN_CASE_BAFFLE_STLS) \
	$(FAN_CASE_REAR_FAN_ADAPTER_STLS)
HOCKEYMOM_CAM_CASE_CORE_STL_NAMES := \
	hockeymom_cam_case_base.stl \
	hockeymom_cam_case_lid.stl \
	hockeymom_cam_case_camera_bracket_1.stl \
	hockeymom_cam_case_camera_bracket_2.stl \
	hockeymom_cam_case_rotating_camera_cartridge.stl \
	hockeymom_cam_case_idler_shaft_cap.stl \
	hockeymom_cam_case_worm_inner_bearing_cap.stl \
	hockeymom_cam_case_worm_outer_bearing_cap.stl \
	hockeymom_cam_case_worm_knurled_thumb_knob.stl
HOCKEYMOM_CAM_CASE_CORE_STLS := $(addprefix $(HOCKEYMON_CAMERA_CASE_DIR)/,$(HOCKEYMOM_CAM_CASE_CORE_STL_NAMES))

HOCKEYMOM_CAM_CASE_ACOUSTIC_STL_NAMES := \
	hockeymom_cam_case_fan_acoustic_trough.stl \
	hockeymom_cam_case_fan_acoustic_lid.stl \
	hockeymom_cam_case_fan_acoustic_boot_seal_1.stl \
	hockeymom_cam_case_fan_acoustic_boot_seal_2.stl
HOCKEYMOM_CAM_CASE_ACOUSTIC_STLS := $(addprefix $(HOCKEYMON_CAMERA_CASE_DIR)/,$(HOCKEYMOM_CAM_CASE_ACOUSTIC_STL_NAMES))
HOCKEYMOM_CAM_CASE_LID_FAN_STL_NAMES := \
	hockeymom_cam_case_lid_fan_fairing.stl \
	hockeymom_cam_case_lid_fan_grille.stl
HOCKEYMOM_CAM_CASE_LID_FAN_STLS := $(addprefix $(HOCKEYMON_CAMERA_CASE_DIR)/,$(HOCKEYMOM_CAM_CASE_LID_FAN_STL_NAMES))
HOCKEYMOM_CAM_CASE_KEYSTONE_TEST_COUPON_STL := \
	$(HOCKEYMON_CAMERA_CASE_DIR)/hockeymom_cam_case_keystone_test_coupon.stl
HOCKEYMOM_CAM_CASE_ACTIVE_FAN_STLS :=
ifneq (,$(filter lid_single lid_pair,$(HOCKEYMOM_FAN_MOUNT_MODE)))
ifeq ($(HOCKEYMOM_LID_FAN_COVER_ENABLED),True)
HOCKEYMOM_CAM_CASE_ACTIVE_FAN_STLS += $(HOCKEYMOM_CAM_CASE_LID_FAN_STLS)
endif
endif
ifeq ($(HOCKEYMOM_FAN_MOUNT_MODE),rear_wall_pair)
ifeq ($(HOCKEYMOM_FAN_ACOUSTIC_ATTENUATOR_ENABLED),True)
HOCKEYMOM_CAM_CASE_ACTIVE_FAN_STLS += $(HOCKEYMOM_CAM_CASE_ACOUSTIC_STLS)
endif
endif
HOCKEYMOM_CAM_CASE_BATTERY_BRACKET_STL := $(HOCKEYMON_CAMERA_CASE_DIR)/hockeymom_cam_case_battery_bracket.stl
HOCKEYMOM_CAM_CASE_ACTIVE_BATTERY_STLS :=
ifeq ($(HOCKEYMOM_REAR_BATTERY_SLOT_ENABLED),True)
HOCKEYMOM_CAM_CASE_ACTIVE_BATTERY_STLS += $(HOCKEYMOM_CAM_CASE_BATTERY_BRACKET_STL)
endif
HOCKEYMOM_CAM_CASE_3MF := $(HOCKEYMON_CAMERA_CASE_DIR)/hockeymom_cam_case.3mf
HOCKEYMOM_CAM_CASE_PLATE_RENDER := $(HOCKEYMON_CAMERA_CASE_DIR)/docs/images/flat_battery_print_plates.png
HOCKEYMOM_CAM_CASE_PLATE_RENDER_SOURCE := $(HOCKEYMON_CAMERA_CASE_DIR)/render_3mf_plate_overview.py
HOCKEYMOM_CAM_CASE_STLS := $(HOCKEYMOM_CAM_CASE_CORE_STLS) \
	$(HOCKEYMOM_CAM_CASE_ACTIVE_FAN_STLS) $(HOCKEYMOM_CAM_CASE_ACTIVE_BATTERY_STLS)
HOCKEYMON_SMALL_FAN_MOUNT_MODE := $(shell $(PDF_PYTHON) -c "import ast; tree=ast.parse(open('$(HOCKEYMON_SMALL_CAMERA_CASE_SOURCE)', encoding='utf-8').read()); print(next(ast.literal_eval(node.value) for node in tree.body if isinstance(node, ast.Assign) and any(isinstance(target, ast.Name) and target.id == 'FAN_MOUNT_MODE' for target in node.targets)))")
HOCKEYMON_SMALL_LID_FAN_COVER_ENABLED := $(shell $(PDF_PYTHON) -c "import ast; tree=ast.parse(open('$(HOCKEYMON_SMALL_CAMERA_CASE_SOURCE)', encoding='utf-8').read()); print(next(ast.literal_eval(node.value) for node in tree.body if isinstance(node, ast.Assign) and any(isinstance(target, ast.Name) and target.id == 'LID_FAN_COVER_ENABLED' for target in node.targets)))")
HOCKEYMON_SMALL_REAR_BATTERY_SLOT_ENABLED := $(shell $(PDF_PYTHON) -c "import ast; tree=ast.parse(open('$(HOCKEYMON_SMALL_CAMERA_CASE_SOURCE)', encoding='utf-8').read()); print(next(ast.literal_eval(node.value) for node in tree.body if isinstance(node, ast.Assign) and any(isinstance(target, ast.Name) and target.id == 'REAR_BATTERY_SLOT_ENABLED' for target in node.targets)))")
HOCKEYMON_SMALL_FAN_ACOUSTIC_ATTENUATOR_ENABLED := $(shell $(PDF_PYTHON) -c "import ast; tree=ast.parse(open('$(HOCKEYMON_SMALL_CAMERA_CASE_SOURCE)', encoding='utf-8').read()); print(next(ast.literal_eval(node.value) for node in tree.body if isinstance(node, ast.Assign) and any(isinstance(target, ast.Name) and target.id == 'FAN_ACOUSTIC_ATTENUATOR_ENABLED' for target in node.targets)))")
HOCKEYMON_SMALL_IDLER_DRIVE_STYLE := $(shell $(PDF_PYTHON) -c "import ast; t=ast.parse(open('$(HOCKEYMON_SMALL_CAMERA_CASE_SOURCE)').read()); print(next(ast.literal_eval(n.value) for n in t.body if isinstance(n,ast.Assign) and any(isinstance(a,ast.Name) and a.id=='CAMERA_IDLER_SECTOR_DRIVE_STYLE' for a in n.targets)))")
# Match Blender's print manifest order, with the pinion before the cap or the post after it.
HOCKEYMON_SMALL_IDLER_STL_NAMES := hockeymon_small_camera_case_idler_shaft_cap.stl
ifeq ($(HOCKEYMON_SMALL_IDLER_DRIVE_STYLE),purchased_wheel_direct)
HOCKEYMON_SMALL_IDLER_STL_NAMES += hockeymon_small_camera_case_pinion_gear_post.stl
else ifeq ($(HOCKEYMON_SMALL_IDLER_DRIVE_STYLE),printed_coaxial_pinion)
HOCKEYMON_SMALL_IDLER_STL_NAMES := hockeymon_small_camera_case_idler_spur_pinion.stl $(HOCKEYMON_SMALL_IDLER_STL_NAMES)
endif
HOCKEYMON_SMALL_CAMERA_CASE_CORE_STLS := $(addprefix $(HOCKEYMON_SMALL_CAMERA_CASE_DIR)/,\
	hockeymon_small_camera_case_base.stl hockeymon_small_camera_case_lid.stl \
	hockeymon_small_camera_case_camera_bracket_1.stl hockeymon_small_camera_case_camera_bracket_2.stl \
	hockeymon_small_camera_case_rotating_camera_cartridge.stl hockeymon_small_camera_case_spring_plunger.stl hockeymon_small_camera_case_cartridge_retainer.stl \
	$(HOCKEYMON_SMALL_IDLER_STL_NAMES) \
	hockeymon_small_camera_case_worm_inner_bearing_cap.stl hockeymon_small_camera_case_worm_outer_bearing_cap.stl \
	hockeymon_small_camera_case_worm_knurled_thumb_knob.stl)
HOCKEYMON_SMALL_CAMERA_CASE_ACOUSTIC_STLS := $(addprefix $(HOCKEYMON_SMALL_CAMERA_CASE_DIR)/,\
	hockeymon_small_camera_case_fan_acoustic_trough.stl hockeymon_small_camera_case_fan_acoustic_lid.stl \
	hockeymon_small_camera_case_fan_acoustic_boot_seal_1.stl hockeymon_small_camera_case_fan_acoustic_boot_seal_2.stl)
HOCKEYMON_SMALL_CAMERA_CASE_LID_FAN_STLS := $(addprefix $(HOCKEYMON_SMALL_CAMERA_CASE_DIR)/,\
	hockeymon_small_camera_case_lid_fan_fairing.stl hockeymon_small_camera_case_lid_fan_grille.stl)
HOCKEYMON_SMALL_CAMERA_CASE_BATTERY_BRACKET_STL := $(HOCKEYMON_SMALL_CAMERA_CASE_DIR)/hockeymon_small_camera_case_battery_bracket.stl
HOCKEYMON_SMALL_FAN_VIBRATION_ISOLATION_ENABLED := $(shell $(PDF_PYTHON) -c "import ast; t=ast.parse(open('$(HOCKEYMON_SMALL_CAMERA_CASE_SOURCE)').read()); print(next(ast.literal_eval(n.value) for n in t.body if isinstance(n,ast.Assign) and any(isinstance(a,ast.Name) and a.id=='FAN_VIBRATION_ISOLATION_ENABLED' for a in n.targets)))")
HOCKEYMON_SMALL_CAMERA_CASE_ACTIVE_FAN_STLS :=
ifneq (,$(filter lid_single lid_pair,$(HOCKEYMON_SMALL_FAN_MOUNT_MODE)))
ifeq ($(HOCKEYMON_SMALL_LID_FAN_COVER_ENABLED),True)
HOCKEYMON_SMALL_CAMERA_CASE_ACTIVE_FAN_STLS += $(HOCKEYMON_SMALL_CAMERA_CASE_LID_FAN_STLS)
endif
endif
ifeq ($(HOCKEYMON_SMALL_FAN_MOUNT_MODE),rear_wall_pair)
ifeq ($(HOCKEYMON_SMALL_FAN_VIBRATION_ISOLATION_ENABLED),True)
HOCKEYMON_SMALL_CAMERA_CASE_ACTIVE_FAN_STLS += $(addprefix $(HOCKEYMON_SMALL_CAMERA_CASE_DIR)/,hockeymon_small_camera_case_fan_gasket_1.stl hockeymon_small_camera_case_fan_gasket_2.stl)
endif
ifeq ($(HOCKEYMON_SMALL_FAN_ACOUSTIC_ATTENUATOR_ENABLED),True)
HOCKEYMON_SMALL_CAMERA_CASE_ACTIVE_FAN_STLS += $(HOCKEYMON_SMALL_CAMERA_CASE_ACOUSTIC_STLS)
endif
endif
HOCKEYMON_SMALL_CAMERA_CASE_ACTIVE_BATTERY_STLS :=
ifeq ($(HOCKEYMON_SMALL_REAR_BATTERY_SLOT_ENABLED),True)
HOCKEYMON_SMALL_CAMERA_CASE_ACTIVE_BATTERY_STLS += $(HOCKEYMON_SMALL_CAMERA_CASE_BATTERY_BRACKET_STL)
endif
HOCKEYMON_SMALL_LID_BRANDING := $(shell $(PDF_PYTHON) -c "import ast; t=ast.parse(open('$(HOCKEYMON_SMALL_CAMERA_CASE_SOURCE)').read()); c={n.targets[0].id:ast.literal_eval(n.value) for n in t.body if isinstance(n,ast.Assign) and isinstance(n.targets[0],ast.Name) and n.targets[0].id in ('FAN_MOUNT_MODE','REAR_HEIGHT_REDUCTION')}; print(c['FAN_MOUNT_MODE']=='rear_wall_pair' and c['REAR_HEIGHT_REDUCTION']==0)")
HOCKEYMON_SMALL_CAMERA_CASE_INLAY_STLS :=
ifeq ($(HOCKEYMON_SMALL_LID_BRANDING),True)
HOCKEYMON_SMALL_CAMERA_CASE_INLAY_STLS := $(HOCKEYMON_SMALL_CAMERA_CASE_DIR)/hockeymon_small_camera_case_lid_logo_inlay.stl
endif
HOCKEYMON_SMALL_REAR_CABLE_ENTRIES := $(shell $(PDF_PYTHON) -c "import ast; t=ast.parse(open('$(HOCKEYMON_SMALL_CAMERA_CASE_SOURCE)').read()); print(next(ast.literal_eval(n.value) for n in t.body if isinstance(n,ast.Assign) and any(isinstance(a,ast.Name) and a.id=='REAR_CABLE_ENTRIES_ENABLED' for a in n.targets)))")
HOCKEYMON_SMALL_CAMERA_CASE_CABLE_STLS :=
ifeq ($(HOCKEYMON_SMALL_FAN_MOUNT_MODE),rear_wall_pair)
ifeq ($(HOCKEYMON_SMALL_REAR_CABLE_ENTRIES),True)
HOCKEYMON_SMALL_CAMERA_CASE_CABLE_STLS := $(addprefix $(HOCKEYMON_SMALL_CAMERA_CASE_DIR)/,hockeymon_small_camera_case_rear_cable_clamp_1.stl hockeymon_small_camera_case_rear_cable_clamp_2.stl)
endif
endif
HOCKEYMON_SMALL_CAMERA_CASE_STLS := $(HOCKEYMON_SMALL_CAMERA_CASE_CABLE_STLS) $(HOCKEYMON_SMALL_CAMERA_CASE_INLAY_STLS) $(HOCKEYMON_SMALL_CAMERA_CASE_CORE_STLS) \
	$(HOCKEYMON_SMALL_CAMERA_CASE_ACTIVE_FAN_STLS) $(HOCKEYMON_SMALL_CAMERA_CASE_ACTIVE_BATTERY_STLS)
HOCKEYMON_SMALL_CAMERA_CASE_PRINT_STLS := \
	$(HOCKEYMON_SMALL_CAMERA_CASE_DIR)/hockeymon_small_camera_case_base.stl \
	$(HOCKEYMON_SMALL_CAMERA_CASE_ACTIVE_BATTERY_STLS) \
	$(HOCKEYMON_SMALL_CAMERA_CASE_DIR)/hockeymon_small_camera_case_lid.stl \
	$(filter-out %_fan_gasket_1.stl %_fan_gasket_2.stl,$(HOCKEYMON_SMALL_CAMERA_CASE_ACTIVE_FAN_STLS)) \
	$(filter-out $(HOCKEYMON_SMALL_CAMERA_CASE_DIR)/hockeymon_small_camera_case_base.stl \
		$(HOCKEYMON_SMALL_CAMERA_CASE_DIR)/hockeymon_small_camera_case_lid.stl,\
		$(HOCKEYMON_SMALL_CAMERA_CASE_CORE_STLS)) \
	$(HOCKEYMON_SMALL_CAMERA_CASE_CABLE_STLS) \
	$(filter %_fan_gasket_1.stl %_fan_gasket_2.stl,$(HOCKEYMON_SMALL_CAMERA_CASE_ACTIVE_FAN_STLS))
HOCKEYMON_SMALL_CAMERA_CASE_3MF := $(HOCKEYMON_SMALL_CAMERA_CASE_DIR)/hockeymon_small_camera_case.3mf
HOCKEYMON_SMALL_CAMERA_CASE_PLATE_RENDER := $(HOCKEYMON_SMALL_CAMERA_CASE_DIR)/docs/images/external_power_print_plates.png
HOCKEYMON_SMALL_CAMERA_CASE_PLATE_RENDER_SOURCE := $(HOCKEYMON_SMALL_CAMERA_CASE_DIR)/render_small_camera_case_3mf_plate_overview.py

# These are emitted only when their corresponding reference/service export
# switches are enabled.  Keep them out of the grouped build prerequisites,
# but include them in cleanup so stale optional artifacts cannot survive a
# configuration change.
HOCKEYMOM_CAM_CASE_OPTIONAL_STL_NAMES := \
	hockeymom_cam_case_ASSEMBLY_REFERENCE_NOT_FOR_PRINT.stl \
	hockeymom_cam_case_lid_fan_cover.stl \
	hockeymom_cam_case_cartridge_removable_front_stop.stl \
	hockeymom_cam_case_purchased_worm_reference.stl \
	hockeymom_cam_case_purchased_worm_wheel_reference.stl \
	hockeymom_cam_case_purchased_4mm_idler_shaft_reference.stl \
	hockeymom_cam_case_idler_spur_pinion.stl \
	hockeymom_cam_case_fan_gasket_1.stl \
	hockeymom_cam_case_fan_gasket_2.stl \
	hockeymom_cam_case_keystone_test_coupon.stl
HOCKEYMOM_CAM_CASE_OPTIONAL_STLS := $(addprefix $(HOCKEYMON_CAMERA_CASE_DIR)/,$(HOCKEYMOM_CAM_CASE_OPTIONAL_STL_NAMES))
HOCKEYMOM_CAM_CASE_ALL_STLS := $(sort \
	$(HOCKEYMOM_CAM_CASE_BATTERY_BRACKET_STL) \
	$(HOCKEYMOM_CAM_CASE_CORE_STLS) \
	$(HOCKEYMOM_CAM_CASE_ACOUSTIC_STLS) \
	$(HOCKEYMOM_CAM_CASE_LID_FAN_STLS) \
	$(HOCKEYMOM_CAM_CASE_OPTIONAL_STLS))
HOCKEYMON_SMALL_CAMERA_CASE_ALL_STLS := $(addprefix $(HOCKEYMON_SMALL_CAMERA_CASE_DIR)/,hockeymon_small_camera_case_spring_plunger.stl hockeymon_small_camera_case_cartridge_retainer.stl hockeymon_small_camera_case_pinion_gear_post.stl hockeymon_small_camera_case_rear_cable_clamp_1.stl hockeymon_small_camera_case_rear_cable_clamp_2.stl) $(subst hockeymom_cam_case,hockeymon_small_camera_case,$(subst $(HOCKEYMON_CAMERA_CASE_DIR),$(HOCKEYMON_SMALL_CAMERA_CASE_DIR),$(HOCKEYMOM_CAM_CASE_ALL_STLS)))

# Purge generated artifacts from before the hockeymom_cam_case rename so an
# update cannot leave obsolete and current parts side by side.
HOCKEYMOM_CAM_CASE_OBSOLETE_STL_NAMES := \
	hockeymom_3_cam_cover_original_style_base.stl \
	hockeymom_3_cam_cover_original_style_lid.stl \
	hockeymom_3_cam_cover_camera_bracket_1.stl \
	hockeymom_3_cam_cover_camera_bracket_2.stl \
	hockeymom_3_cam_cover_rotating_camera_cartridge.stl \
	hockeymom_3_cam_cover_idler_shaft_cap.stl \
	hockeymom_3_cam_cover_worm_inner_bearing_cap.stl \
	hockeymom_3_cam_cover_worm_outer_bearing_cap.stl \
	hockeymom_3_cam_cover_fan_acoustic_trough.stl \
	hockeymom_3_cam_cover_fan_acoustic_lid.stl \
	hockeymom_3_cam_cover_fan_acoustic_boot_seal_1.stl \
	hockeymom_3_cam_cover_fan_acoustic_boot_seal_2.stl \
	hockeymom_3_cam_cover_ASSEMBLY_REFERENCE_NOT_FOR_PRINT.stl \
	hockeymom_3_cam_cover_cartridge_removable_front_stop.stl \
	hockeymom_3_cam_cover_purchased_worm_reference.stl \
	hockeymom_3_cam_cover_purchased_worm_wheel_reference.stl \
	hockeymom_3_cam_cover_purchased_4mm_idler_shaft_reference.stl \
	hockeymom_3_cam_cover_idler_spur_pinion.stl \
	hockeymom_3_cam_cover_fan_gasket_1.stl \
	hockeymom_3_cam_cover_fan_gasket_2.stl
HOCKEYMOM_CAM_CASE_OBSOLETE_STLS := $(addprefix $(HOCKEYMON_CAMERA_CASE_DIR)/,$(HOCKEYMOM_CAM_CASE_OBSOLETE_STL_NAMES))

STL_FILES := \
	$(FLAT_FAN_COVER_STLS) \
	$(WRAPPING_FAN_COVER_STLS) \
	$(HORN_STLS) \
	$(MISSION1_DUMMY_STLS) \
	$(MISSION1_FIELD_CASE_STLS) \
	$(DUAL_FAN_STLS) \
	$(FAN_SILENCER_STLS) \
	$(FAN_CASE_STLS)

.DEFAULT_GOAL := print_targets
.DELETE_ON_ERROR:

.PHONY: \
	all print_targets dim-pdf check-dim-pdf-sync \
	dual-fan-dim-pdf check-dual-fan-dim-pdf-sync \
	fan-case-dim-pdf check-fan-case-dim-pdf-sync \
	mission1-field-case-dim-pdf check-mission1-field-case-dim-pdf-sync hockeymon-small-camera-case-dim-pdf check-hockeymon-small-camera-case-dim-pdf-sync \
	flat-fan-cover wrapping-fan-cover horn horn-renderings mission1-dummy mission1-field-case mission1-field-case-plate-overview dual-fan fan-silencer \
	fan-silencer-cross-section fan-silencer-mounted-view fan-case hockeymon-camera-case hockeymon-camera-case-plate-overview hockeymon-small-camera-case hockeymon-small-camera-case-plate-overview hockeymom-cam-case \
	hockeymon-sports-camera hockeymon-sports-camera-renderings check-hockeymon-sports-camera clean-hockeymon-sports-camera \
	hockeymom-keystone-test-coupon check-hockeymon-battery-slot check-hockeymon-fan-cover check-hockeymon-eye-closures check-hockeymon-small-camera-case check-mission1-field-case-scene check-print-3mf \
	clean clean-flat-fan-cover clean-wrapping-fan-cover clean-horn \
	clean-mission1-dummy clean-mission1-field-case clean-dual-fan clean-fan-silencer clean-fan-case clean-hockeymom-cam-case clean-hockeymon-small-camera-case \
	clean-dim-pdf clean-dual-fan-dim-pdf clean-fan-case-dim-pdf \
	clean-mission1-field-case-dim-pdf clean-hockeymon-small-camera-case-dim-pdf

# Keep every generated dimension guide synchronized with its model sources.
# Each PDF target also depends on its generator, so any configuration or
# documentation-layout change is reflected by the next normal `make all`.
all: $(STL_FILES) $(MISSION1_FIELD_CASE_3MF) $(HOCKEYMOM_CAM_CASE_STLS) $(HOCKEYMOM_CAM_CASE_3MF) \
	$(HOCKEYMON_SPORTS_PRINTS) $(DUAL_FAN_DIMENSION_PDF) $(FAN_CASE_DIMENSION_PDF) \
	$(MISSION1_FIELD_CASE_DIMENSION_PDF) $(DIMENSION_PDF) \
	check-dual-fan-dim-pdf-sync check-fan-case-dim-pdf-sync \
	check-mission1-field-case-dim-pdf-sync check-dim-pdf-sync

print_targets:
	@printf '%s\n' \
		"Available make targets (run 'make <target>'):" \
		'' \
		'Print Builds' \
		'------------' \
		'diy-lapdock               Build and validate the folding monitor/keyboard case, 3MF, and previews.' \
		'all                       Build all print files and synchronized dimension PDFs.' \
		'flat-fan-cover            Build the flat fan cover STL.' \
		'wrapping-fan-cover        Build the wrapping fan cover STL.' \
		'horn                      Build the parametric horn STL.' \
		'mission1-dummy            Build the recreated GoPro Mission 1 dummy STL.' \
		'mission1-field-case       Build the expanded case STLs and labeled all-parts 3MF project.' \
		'mission1-field-case-compact  Build the original compact kit in its own directory.' \
		'dual-fan                  Build the fan holder and both GoPro adapter variants; optional splitter follows CONFIG.' \
		'fan-silencer              Build a fan silencer; set FAN_SILENCER_SIZE=40/60/80/120.' \
		'fan-case                  Build the case, optional rear-fan horn, baffle, buttons, gate, and keeper STLs.' \
		'hockeymon-camera-case     Build all HockeyMON camera-case component STLs.' \
		'hockeymon-small-camera-case  Build all HockeyMON small-camera-case component STLs and 3MF.' \
		'hockeymon-sports-camera   Build and check the dual-IMX477 case STLs and 3MF.' \
		'hockeymom-cam-case        Backward-compatible alias for hockeymon-camera-case.' \
		'hockeymom-keystone-test-coupon  Build a small standalone keystone socket fit-test STL.' \
		'' \
		'Renders' \
		'-------' \
		'hockeymon-sports-camera-renderings  Render the assemblies and actual 3MF plates.' \
		'horn-renderings             Render default and mixed-size standard-fan horns.' \
		'mission1-field-case-plate-overview  Render the actual labeled all-parts 3MF plates.' \
		'check-mission1-field-case-scene  Generate and validate both case/lid scene variants.' \
		'fan-silencer-cross-section  Render its assembled case/silencer/fan center section.' \
		'fan-silencer-mounted-view  Render the silencer mounted on its fan intake.' \
		'' \
		'Documentation' \
		'-------------' \
		'dual-fan-dim-pdf          Build the dual-fan holder configuration dimension PDF.' \
		'check-dual-fan-dim-pdf-sync  Verify dual-fan PDF synchronization and drawing coverage.' \
		'fan-case-dim-pdf          Build the fan-case configuration dimension PDF.' \
		'check-fan-case-dim-pdf-sync  Verify PDF synchronization and engineering-drawing coverage.' \
		'mission1-field-case-dim-pdf  Build the Mission 1 field-case configuration dimension PDF.' \
		'check-mission1-field-case-dim-pdf-sync  Verify field-case PDF synchronization and drawing coverage.' \
		'dim-pdf                   Build the Hockeymom camera-case configuration dimension PDF.' \
		'check-dim-pdf-sync        Verify the PDF matches its model and generator sources.' \
		'hockeymon-small-camera-case-dim-pdf  Build the small-camera-case configuration dimension PDF.' \
		'check-hockeymon-small-camera-case-dim-pdf-sync  Verify the small-case PDF matches its sources.' \
		'' \
		'Cleanup' \
		'-------' \
		'clean                     Remove all generated print and dimension-PDF files.' \
		'clean-flat-fan-cover      Remove the flat fan cover STL.' \
		'clean-wrapping-fan-cover  Remove the wrapping fan cover STL.' \
		'clean-horn                Remove the parametric horn STL.' \
		'clean-mission1-dummy      Remove the Mission 1 dummy STL.' \
		'clean-mission1-field-case Remove all dual Mission 1 field-case print outputs.' \
		'clean-dual-fan            Remove the dual-fan holder and adapter STLs.' \
		'clean-fan-silencer        Remove fan-silencer STLs and generated render images.' \
		'clean-fan-case            Remove all fan-case STLs.' \
		'clean-hockeymom-cam-case  Remove all Hockeymom camera-case STLs.' \
		'clean-hockeymon-small-camera-case  Remove all HockeyMON small-camera-case print outputs.' \
		'clean-dual-fan-dim-pdf    Remove the dual-fan configuration dimension PDF.' \
		'clean-fan-case-dim-pdf    Remove the fan-case configuration dimension PDF.' \
		'clean-mission1-field-case-dim-pdf  Remove the Mission 1 field-case configuration dimension PDF.' \
		'clean-dim-pdf             Remove the Hockeymom camera-case configuration dimension PDF.' \
		'' \
		'Meta' \
		'----' \
		'print_targets             Show this help text.'

flat-fan-cover: $(FLAT_FAN_COVER_STLS)
wrapping-fan-cover: $(WRAPPING_FAN_COVER_STLS)
horn: $(HORN_STLS)
horn-renderings: $(HORN_RENDERINGS)
mission1-dummy: $(MISSION1_DUMMY_STLS)
mission1-field-case: $(MISSION1_FIELD_CASE_OUTPUTS)
mission1-field-case-plate-overview: $(MISSION1_FIELD_CASE_PLATE_RENDER)

check-mission1-hardcase-exterior:
	$(RUN_BLENDER) \
		--python $(MISSION1_FIELD_CASE_DIR)/check_mission1_hardcase_exterior.py

check-mission1-field-case-scene:
	$(RUN_BLENDER) \
		--python $(MISSION1_FIELD_CASE_SCENE_CHECK_SOURCE)

.PHONY: mission1-field-case-compact check-mission1-hardcase-exterior
mission1-field-case-compact:
	mkdir -p $(MISSION1_FIELD_CASE_DIR)/compact
	$(RUN_BLENDER) --python-expr \
		"import os; p='$(MISSION1_FIELD_CASE_SOURCE)'; ns={'__name__':'compact_case','__file__':p,'EXPANDED_ACCESSORY_STORAGE':False}; exec(compile(open(p,'rb').read(),p,'exec'),ns); ns['EXPORT_STL']=True; ns['EXPORT_DIRECTORY']=os.path.abspath('$(MISSION1_FIELD_CASE_DIR)/compact'); ns['build_mission1_field_case']()"

dual-fan: $(DUAL_FAN_STLS)
fan-silencer: $(FAN_SILENCER_STLS)
fan-silencer-cross-section: $(FAN_SILENCER_CROSS_SECTION)
fan-silencer-mounted-view: $(FAN_SILENCER_MOUNTED_VIEW)
fan-case: $(FAN_CASE_STLS)
dual-fan-dim-pdf: $(DUAL_FAN_DIMENSION_PDF)
fan-case-dim-pdf: $(FAN_CASE_DIMENSION_PDF)
mission1-field-case-dim-pdf: $(MISSION1_FIELD_CASE_DIMENSION_PDF)
dim-pdf: $(DIMENSION_PDF)
hockeymon-small-camera-case-dim-pdf: $(SMALL_CAMERA_CASE_DIMENSION_PDF)

check-dual-fan-dim-pdf-sync: $(DUAL_FAN_DIMENSION_PDF)
	$(PDF_PYTHON) $(DUAL_FAN_PDF_SOURCE) --check-sync

check-dim-pdf-sync: $(DIMENSION_PDF)
	$(PDF_PYTHON) $(HOCKEYMON_CAMERA_CASE_PDF_SOURCE) --check-sync

check-hockeymon-small-camera-case-dim-pdf-sync: $(SMALL_CAMERA_CASE_DIMENSION_PDF)
	$(PDF_PYTHON) $(HOCKEYMON_SMALL_CAMERA_CASE_PDF_SOURCE) --check-sync

check-fan-case-dim-pdf-sync: $(FAN_CASE_DIMENSION_PDF)
	$(PDF_PYTHON) $(FAN_CASE_PDF_SOURCE) --check-sync

check-mission1-field-case-dim-pdf-sync: $(MISSION1_FIELD_CASE_DIMENSION_PDF)
	$(PDF_PYTHON) $(MISSION1_FIELD_CASE_PDF_SOURCE) --check-sync

$(DIMENSION_PDF): $(HOCKEYMON_CAMERA_CASE_PDF_SOURCE) \
	$(HOCKEYMON_CAMERA_CASE_SOURCE) $(MISSION1_DUMMY_SOURCE) \
	$(FAN_PRESET_SOURCE)
	$(PDF_PYTHON) $<

$(SMALL_CAMERA_CASE_DIMENSION_PDF): $(HOCKEYMON_SMALL_CAMERA_CASE_PDF_SOURCE) \
	$(HOCKEYMON_SMALL_CAMERA_CASE_SOURCE) $(MISSION1_DUMMY_SOURCE) \
	$(FAN_PRESET_SOURCE)
	$(PDF_PYTHON) $<

$(FAN_CASE_DIMENSION_PDF): $(FAN_CASE_PDF_SOURCE) \
	$(FAN_CASE_SOURCE) $(FAN_PRESET_SOURCE) $(FAN_CASE_STLS)
	BLENDER="$(MODEL_BLENDER)" $(PDF_PYTHON) $<

$(DUAL_FAN_DIMENSION_PDF): $(DUAL_FAN_PDF_SOURCE) \
	$(DUAL_FAN_SOURCE) $(FAN_PRESET_SOURCE) $(DUAL_FAN_STLS)
	$(PDF_PYTHON) $<

# The field-case model imports the dummy, dual-fan, fan-case and wrapping-cover
# generators for its clearance math, so the guide has to be rebuilt when any of
# them changes.  It projects the auxiliary TPU and organizer parts too, which is
# why both STL groups are listed.
$(MISSION1_FIELD_CASE_DIMENSION_PDF): $(MISSION1_FIELD_CASE_PDF_SOURCE) \
	$(MISSION1_FIELD_CASE_SOURCE) $(MISSION1_DUAL_FAN_LOADOUT_SOURCE) $(MISSION1_LENS_CAP_SOURCE) $(MISSION1_DUMMY_SOURCE) $(DUAL_FAN_SOURCE) \
	$(FAN_CASE_SOURCE) $(WRAPPING_FAN_COVER_SOURCE) $(FAN_PRESET_SOURCE) \
	$(MISSION1_FIELD_CASE_STLS) $(MISSION1_FIELD_CASE_AUXILIARY_STLS)
	$(PDF_PYTHON) $<

# Load a generator without triggering its __main__ block, build its selected
# object, and export that selection. These two scripts intentionally do not
# contain their own STL-export option.
define export_selected_object
	$(RUN_BLENDER) --python-expr \
		"import bpy, os; p='$(1)'; ns={'__name__':'make_stl','__file__':p}; exec(compile(open(p,'rb').read(),p,'exec'),ns); obj=ns['$(2)'](); ns['select_only'](obj); out=os.path.abspath('$@'); (bpy.ops.wm.stl_export(filepath=out,export_selected_objects=True) if hasattr(bpy.ops.wm,'stl_export') else bpy.ops.export_mesh.stl(filepath=out,use_selection=True))"
endef

# Load a generator, override its disabled export flag and output path, then
# call its normal build entry point.
define run_single_output_generator
	$(RUN_BLENDER) --python-expr \
		"p='$(1)'; ns={'__name__':'make_stl','__file__':p}; exec(compile(open(p,'rb').read(),p,'exec'),ns); ns['EXPORT_STL']=True; ns['$(3)']='$@'; ns['$(2)']()"
endef

$(FLAT_FAN_COVER_STLS): $(FLAT_FAN_COVER_SOURCE)
	$(call export_selected_object,$<,build_flat_fan_cover)

$(WRAPPING_FAN_COVER_STLS): $(WRAPPING_FAN_COVER_SOURCE)
	$(call export_selected_object,$<,build_wrapping_fan_cover)

$(HORN_STLS): $(HORN_SOURCE) $(FAN_PRESET_SOURCE)
	$(call run_single_output_generator,$<,build_horn,EXPORT_STL_PATH)

$(HORN_RENDERINGS) &: $(HORN_RENDER_SOURCE) $(HORN_SOURCE) $(FAN_PRESET_SOURCE)
	$(RUN_BLENDER) --python $<

$(MISSION1_DUMMY_STLS): $(MISSION1_DUMMY_SOURCE)
	$(call run_single_output_generator,$<,main,EXPORT_PATH)

# One generator emits every printable field-case component plus the multicolor
# project. Exact reference mockups remain enabled so any dual-fan source change
# is collision-tested against the current cradle, tray, and lid pad before the
# explicit printable parts are exported. The grouped rule records that one
# invocation updates the complete kit while retaining normal timestamp-based
# incremental builds.
# These outputs are validated in a staging directory. Keep existing peers
# when GNU Make handles a failed or interrupted grouped recipe.
.PRECIOUS: $(MISSION1_FIELD_CASE_OUTPUTS)
$(MISSION1_FIELD_CASE_OUTPUTS) &: $(MISSION1_FIELD_CASE_SOURCE) \
	$(MISSION1_DUAL_FAN_LOADOUT_SOURCE) $(MISSION1_LENS_CAP_SOURCE) \
	$(MISSION1_DUMMY_SOURCE) $(DUAL_FAN_SOURCE) $(FAN_CASE_SOURCE) \
	$(WRAPPING_FAN_COVER_SOURCE) $(FAN_PRESET_SOURCE) \
	$(MISSION1_FIELD_CASE_DIR)/build_print_project.py
	$(RUN_BLENDER) --python $(MISSION1_FIELD_CASE_DIR)/build_print_project.py -- $(MISSION1_FIELD_CASE_OUTPUTS) \
		--retire $(MISSION1_FIELD_CASE_OBSOLETE_STLS)

$(MISSION1_FIELD_CASE_PLATE_RENDER): $(MISSION1_FIELD_CASE_3MF) \
	$(MISSION1_FIELD_CASE_PLATE_RENDER_SOURCE)
	$(RUN_BLENDER) \
		--python $(MISSION1_FIELD_CASE_PLATE_RENDER_SOURCE) -- \
		--input "$(abspath $(MISSION1_FIELD_CASE_3MF))" \
		--output "$(abspath $@)"
	$(PDF_PYTHON) -c "from pathlib import Path; path=Path('$@'); assert path.is_file() and path.stat().st_size > 0, f'Missing plate-overview render: {path}'"

$(DUAL_FAN_STLS) &: $(DUAL_FAN_SOURCE) $(FAN_PRESET_SOURCE)
	$(RM) $(DUAL_FAN_ALL_STLS) $(DUAL_FAN_OPTIONAL_STLS) $(DUAL_FAN_BUILD_SENTINEL)
	cd $(DUAL_FAN_DIR) && $(RUN_BLENDER) --python-expr \
		"import os,sys; p=os.path.abspath('dual_fan_parametric_blender.py'); sys.path.insert(0,os.path.dirname(p)); ns={'__name__':'make_stl','__file__':p}; exec(compile(open(p,'rb').read(),p,'exec'),ns); ns['EXPORT_STL']=True; ns['EXPORT_STL_PATH']='$(notdir $(DUAL_FAN_HOLDER_STL))'; ns['build_dual_fan'](); __import__('pathlib').Path('$(notdir $(DUAL_FAN_BUILD_SENTINEL))').write_text('complete',encoding='utf-8')"
	$(PDF_PYTHON) -c "from pathlib import Path; sentinel=Path('$(DUAL_FAN_BUILD_SENTINEL)'); paths=[Path(name) for name in '$(DUAL_FAN_STLS)'.split()]+[sentinel]; missing=[str(path) for path in paths if not path.is_file() or path.stat().st_size == 0]; assert not missing, f'Missing Blender outputs: {missing}'; sentinel.unlink()"

$(FAN_SILENCER_STLS): $(FAN_SILENCER_SOURCE_DEPS)
	$(RM) $(FAN_SILENCER_STLS) $(FAN_SILENCER_OBSOLETE_STLS)
	$(RUN_BLENDER) --python-expr \
		"import os,sys; p='$<'; sys.path.insert(0,os.path.dirname(os.path.abspath(p))); ns={'__name__':'make_stl','__file__':p}; exec(compile(open(p,'rb').read(),p,'exec'),ns); ns['FAN_SIZE_MM']=$(FAN_SILENCER_SIZE); ns['EXPORT_STL']=True; ns['EXPORT_STL_PATH']='$@'; ns['build_gopro_fan_silencer']()"
	$(PDF_PYTHON) -c "from pathlib import Path; paths=[Path(name) for name in '$(FAN_SILENCER_STLS)'.split()]; missing=[str(path) for path in paths if not path.is_file() or path.stat().st_size == 0]; assert not missing, f'Missing Blender outputs: {missing}'"

$(FAN_SILENCER_CROSS_SECTION): $(FAN_SILENCER_SOURCE_DEPS)
	$(RM) $@
	$(RUN_BLENDER) --python-expr \
		"import os,sys; p='$<'; sys.path.insert(0,os.path.dirname(os.path.abspath(p))); ns={'__name__':'make_cross_section','__file__':p}; exec(compile(open(p,'rb').read(),p,'exec'),ns); ns['FAN_SIZE_MM']=$(FAN_SILENCER_SIZE); ns['RENDER_CROSS_SECTION']=True; ns['CROSS_SECTION_PATH']='$@'; ns['build_gopro_fan_silencer']()"
	$(PDF_PYTHON) -c "from pathlib import Path; path=Path('$@'); assert path.is_file() and path.stat().st_size > 0, f'Missing Blender output: {path}'"

$(FAN_SILENCER_MOUNTED_VIEW): $(FAN_SILENCER_SOURCE_DEPS)
	$(RM) $@
	$(RUN_BLENDER) --python-expr \
		"import os,sys; p='$<'; sys.path.insert(0,os.path.dirname(os.path.abspath(p))); ns={'__name__':'make_mounted_view','__file__':p}; exec(compile(open(p,'rb').read(),p,'exec'),ns); ns['FAN_SIZE_MM']=$(FAN_SILENCER_SIZE); ns['RENDER_MOUNTED_VIEW']=True; ns['MOUNTED_VIEW_PATH']='$@'; ns['build_gopro_fan_silencer']()"
	$(PDF_PYTHON) -c "from pathlib import Path; path=Path('$@'); assert path.is_file() and path.stat().st_size > 0, f'Missing Blender output: {path}'"

# Grouped targets tell make that one Blender run creates every listed file.
$(FAN_CASE_STLS) &: $(FAN_CASE_SOURCE) $(FAN_PRESET_SOURCE)
	$(RM) $(FAN_CASE_ALL_STLS)
	$(RUN_BLENDER) --python-expr \
		"import os,sys; p='$<'; sys.path.insert(0,os.path.dirname(os.path.abspath(p))); ns={'__name__':'make_stl','__file__':p}; exec(compile(open(p,'rb').read(),p,'exec'),ns); ns['EXPORT_STL']=True; ns['EXPORT_DIRECTORY']='$(CURDIR)/$(FAN_CASE_DIR)'; ns['build_gopro_fan_case']()"

# Grouped targets tell make that one Blender run creates every default
# Hockeymom component.  This keeps direct component targets useful and avoids
# rebuilding an unchanged cover every time `make all` is run.  Artifacts behind
# explicit opt-in export switches remain outside this group.
$(HOCKEYMOM_CAM_CASE_STLS) $(HOCKEYMOM_CAM_CASE_3MF) &: $(HOCKEYMON_CAMERA_CASE_SOURCE) \
	$(MISSION1_DUMMY_SOURCE) $(FAN_PRESET_SOURCE) common/print_3mf.py
	$(RM) $(HOCKEYMOM_CAM_CASE_3MF) $(HOCKEYMOM_CAM_CASE_ALL_STLS) \
		$(HOCKEYMOM_CAM_CASE_OBSOLETE_STLS) \
		$(HOCKEYMOM_CAM_CASE_OBSOLETE_IMAGES)
	$(RUN_BLENDER) --python-expr \
		"p='$<'; ns={'__name__':'make_stl','__file__':p}; exec(compile(open(p,'rb').read(),p,'exec'),ns); ns['EXPORT_STL']=True; ns['EXPORT_DIRECTORY']='$(CURDIR)/$(HOCKEYMON_CAMERA_CASE_DIR)'; ns['EXPORT_3MF']=True; ns['build_hockeymom_cam_case']()"
	$(PDF_PYTHON) -c "from pathlib import Path; paths=[Path(name) for name in '$(HOCKEYMOM_CAM_CASE_STLS) $(HOCKEYMOM_CAM_CASE_3MF)'.split()]; missing=[str(path) for path in paths if not path.is_file() or path.stat().st_size == 0]; assert not missing, f'Missing Blender outputs: {missing}'"

hockeymon-camera-case: $(HOCKEYMOM_CAM_CASE_STLS) $(HOCKEYMOM_CAM_CASE_3MF)
hockeymon-camera-case-plate-overview: $(HOCKEYMOM_CAM_CASE_PLATE_RENDER)
hockeymom-cam-case: hockeymon-camera-case

# Keep the small case self-contained: its exports use only small-case names
# and are rebuilt together with their print project.
$(HOCKEYMON_SMALL_CAMERA_CASE_STLS) $(HOCKEYMON_SMALL_CAMERA_CASE_3MF) &: $(HOCKEYMON_SMALL_CAMERA_CASE_SOURCE) \
	$(MISSION1_DUMMY_SOURCE) $(FAN_PRESET_SOURCE) common/print_3mf.py common/lid_branding.py \
	$(MISSION1_FIELD_CASE_SOURCE) $(HOCKEYMON_SMALL_CAMERA_CASE_DIR)/small_camera_print.py \
	$(HOCKEYMON_SMALL_CAMERA_CASE_DIR)/bambu_p1s_petg_hf_tpu_ams.json
	$(RM) $(HOCKEYMON_SMALL_CAMERA_CASE_3MF) $(HOCKEYMON_SMALL_CAMERA_CASE_ALL_STLS) $(HOCKEYMON_SMALL_CAMERA_CASE_DIR)/hockeymon_small_camera_case_lid_logo_inlay.stl
	$(RUN_BLENDER) --python-expr \
		"p='$<'; ns={'__name__':'make_stl','__file__':p}; exec(compile(open(p,'rb').read(),p,'exec'),ns); ns['EXPORT_STL']=True; ns['EXPORT_DIRECTORY']='$(CURDIR)/$(HOCKEYMON_SMALL_CAMERA_CASE_DIR)'; ns['EXPORT_3MF']=True; ns['build_hockeymon_small_camera_case']()"
	$(PDF_PYTHON) -c "from pathlib import Path; paths=[Path(name) for name in '$(HOCKEYMON_SMALL_CAMERA_CASE_STLS) $(HOCKEYMON_SMALL_CAMERA_CASE_3MF)'.split()]; missing=[str(path) for path in paths if not path.is_file() or path.stat().st_size == 0]; assert not missing, f'Missing Blender outputs: {missing}'"
	$(PDF_PYTHON) -c "import sys; from pathlib import Path; sys.path.insert(0, 'common'); from print_3mf import validate_print_project; sys.path.insert(0, '$(HOCKEYMON_SMALL_CAMERA_CASE_DIR)'); from small_camera_print import lid_inlays; validate_print_project(Path('$(HOCKEYMON_SMALL_CAMERA_CASE_3MF)'), [Path(path) for path in '$(HOCKEYMON_SMALL_CAMERA_CASE_PRINT_STLS)'.split()], inlays=lid_inlays(Path('$(HOCKEYMON_SMALL_CAMERA_CASE_DIR)')) if '$(HOCKEYMON_SMALL_CAMERA_CASE_INLAY_STLS)' else {})"

hockeymon-small-camera-case: $(HOCKEYMON_SMALL_CAMERA_CASE_STLS) $(HOCKEYMON_SMALL_CAMERA_CASE_3MF)
hockeymon-small-camera-case-plate-overview: $(HOCKEYMON_SMALL_CAMERA_CASE_PLATE_RENDER)

HOCKEYMON_SMALL_EXTERNAL_POWER_RENDERS := $(addprefix $(HOCKEYMON_SMALL_CAMERA_CASE_DIR)/docs/images/,external_power_open.png external_power_retention.png external_power_usb.png external_power_rear.png external_power_bottom.png external_power_lid.png external_power_cable_clamps.png external_power_mount.png external_power_front_wall.png)
.PHONY: hockeymon-small-camera-case-renderings
hockeymon-small-camera-case-renderings: $(HOCKEYMON_SMALL_EXTERNAL_POWER_RENDERS) $(HOCKEYMON_SMALL_CAMERA_CASE_PLATE_RENDER)

$(HOCKEYMON_SMALL_EXTERNAL_POWER_RENDERS) &: $(HOCKEYMON_SMALL_CAMERA_CASE_SOURCE) \
	$(HOCKEYMON_SMALL_CAMERA_CASE_DIR)/render_small_camera_case_external_power.py $(MISSION1_DUMMY_SOURCE) $(FAN_PRESET_SOURCE) common/lid_branding.py $(MISSION1_FIELD_CASE_SOURCE)
	$(RUN_BLENDER) --python $(HOCKEYMON_SMALL_CAMERA_CASE_DIR)/render_small_camera_case_external_power.py

$(HOCKEYMON_SMALL_CAMERA_CASE_PLATE_RENDER): $(HOCKEYMON_SMALL_CAMERA_CASE_3MF) \
	$(HOCKEYMON_SMALL_CAMERA_CASE_PLATE_RENDER_SOURCE) $(MISSION1_FIELD_CASE_PLATE_RENDER_SOURCE)
	$(RUN_BLENDER) --python $(HOCKEYMON_SMALL_CAMERA_CASE_PLATE_RENDER_SOURCE) -- \
		--input "$(abspath $(HOCKEYMON_SMALL_CAMERA_CASE_3MF))" --output "$(abspath $@)"
	$(PDF_PYTHON) -c "from pathlib import Path; path=Path('$@'); assert path.is_file() and path.stat().st_size > 0, f'Missing plate-overview render: {path}'"

$(HOCKEYMOM_CAM_CASE_PLATE_RENDER): $(HOCKEYMOM_CAM_CASE_3MF) \
	$(HOCKEYMOM_CAM_CASE_PLATE_RENDER_SOURCE) $(MISSION1_FIELD_CASE_PLATE_RENDER_SOURCE)
	$(RUN_BLENDER) \
		--python $(HOCKEYMOM_CAM_CASE_PLATE_RENDER_SOURCE) -- \
		--input "$(abspath $(HOCKEYMOM_CAM_CASE_3MF))" --output "$(abspath $@)"
	$(PDF_PYTHON) -c "from pathlib import Path; path=Path('$@'); assert path.is_file() and path.stat().st_size > 0, f'Missing plate-overview render: {path}'"

# A slicer that saves in place leaves a project newer than its sources that the
# generator did not write, so it lacks the manifest named in common/print_3mf.py.
# ZIP member names are stored uncompressed, which keeps this check cheap enough
# to run for every goal. Rebuild such a project and overwrite the slicer save.
ifneq ($(shell LC_ALL=C grep -qsF Metadata/print_manifest.json $(HOCKEYMON_SPORTS_3MF) || echo rebuild),)
.PHONY: $(HOCKEYMON_SPORTS_3MF)
endif
ifneq ($(shell LC_ALL=C grep -qsF Metadata/print_manifest.json $(HOCKEYMON_SPORTS_GENERATED)/purchased_drive_fit_references.3mf || echo rebuild),)
.PHONY: $(HOCKEYMON_SPORTS_GENERATED)/purchased_drive_fit_references.3mf
endif

# These outputs are staged and validated before they are moved into place. Keep
# existing outputs when GNU Make handles a failed or interrupted grouped
# recipe; successful builds replace the fixed filenames without backups.
.PRECIOUS: $(HOCKEYMON_SPORTS_PRINTS)
$(HOCKEYMON_SPORTS_PRINTS) &: $(HOCKEYMON_SPORTS_SOURCE) $(HOCKEYMON_SPORTS_DIR)/camera_modules.py $(HOCKEYMON_SPORTS_DIR)/panorama.py $(HOCKEYMON_SPORTS_DIR)/b0251_reference.json.gz $(HOCKEYMON_SPORTS_DIR)/p3768_rear_io.py $(HOCKEYMON_SPORTS_DIR)/bambu_p1s_petg_hf.json $(HOCKEYMON_CAMERA_CASE_SOURCE) common/print_3mf.py common/lid_branding.py $(MISSION1_FIELD_CASE_SOURCE)
	$(RUN_BLENDER) --python $<

hockeymon-sports-camera: check-hockeymon-sports-camera

check-hockeymon-sports-camera: $(HOCKEYMON_SPORTS_PRINTS)
	$(RUN_BLENDER) --python $(HOCKEYMON_SPORTS_DIR)/check_sports_camera.py

hockeymon-sports-camera-renderings: $(HOCKEYMON_SPORTS_ASSEMBLY_RENDERS) $(HOCKEYMON_SPORTS_PLATE_OVERVIEW)

$(HOCKEYMON_SPORTS_ASSEMBLY_RENDERS) &: $(HOCKEYMON_SPORTS_DIR)/render_sports_camera.py \
	$(HOCKEYMON_SPORTS_SCENE) $(HOCKEYMON_SPORTS_SOURCE) $(HOCKEYMON_SPORTS_DIR)/p3768_rear_io.py $(HOCKEYMON_CAMERA_CASE_SOURCE)
	$(RUN_BLENDER) --python $<

$(HOCKEYMON_SPORTS_PLATE_OVERVIEW) &: $(HOCKEYMON_SPORTS_DIR)/render_3mf_plate_overview.py \
	$(HOCKEYMON_SPORTS_3MF) $(HOCKEYMON_SPORTS_DRIVE_REFS) $(MISSION1_FIELD_CASE_PLATE_RENDER_SOURCE)
	$(RUN_BLENDER) --python $<

clean-hockeymon-sports-camera:
	$(RM) $(HOCKEYMON_SPORTS_PRINTS) $(HOCKEYMON_SPORTS_ASSEMBLY_RENDERS) $(HOCKEYMON_SPORTS_PLATE_OVERVIEW)

check-hockeymon-eye-closures:
	$(RUN_BLENDER) \
		--python $(HOCKEYMON_CAMERA_CASE_DIR)/check_lid_eye_closures.py

check-hockeymon-small-camera-case: hockeymon-small-camera-case
	$(PDF_PYTHON) $(HOCKEYMON_SMALL_CAMERA_CASE_DIR)/check_small_camera_case_print.py
	$(RUN_BLENDER) --python $(HOCKEYMON_SMALL_CAMERA_CASE_DIR)/check_small_camera_case_front_wall.py
	$(RUN_BLENDER) --python $(HOCKEYMON_SMALL_CAMERA_CASE_DIR)/check_small_camera_case_wide_yaw.py
	$(RUN_BLENDER) --python $(HOCKEYMON_SMALL_CAMERA_CASE_DIR)/check_small_camera_case_bottom_mount.py
	$(RUN_BLENDER) --python $(HOCKEYMON_SMALL_CAMERA_CASE_DIR)/check_small_camera_case_pinion_post.py
	$(RUN_BLENDER) --python $(HOCKEYMON_SMALL_CAMERA_CASE_DIR)/check_small_camera_case_lid_fasteners.py
	$(PDF_PYTHON) $(HOCKEYMON_SMALL_CAMERA_CASE_DIR)/check_small_camera_case_dimension_pdf.py
	$(RUN_BLENDER) --python $(HOCKEYMON_SMALL_CAMERA_CASE_DIR)/check_small_camera_case_external_power.py
	$(RUN_BLENDER) --python $(HOCKEYMON_SMALL_CAMERA_CASE_DIR)/check_small_camera_case_lid_eye_closures.py
	$(RUN_BLENDER) --python $(HOCKEYMON_SMALL_CAMERA_CASE_DIR)/check_small_camera_case_rear_battery_slot.py
	$(RUN_BLENDER) --python $(HOCKEYMON_SMALL_CAMERA_CASE_DIR)/check_small_camera_case_streamlined_fan_cover.py

.PHONY: check-hockeymon-small-camera-case-supports
# Optional slicer integration check; requires Bambu Studio and headless Xvfb.
check-hockeymon-small-camera-case-supports: hockeymon-small-camera-case
	$(PDF_PYTHON) $(HOCKEYMON_SMALL_CAMERA_CASE_DIR)/check_small_camera_case_supports.py

check-print-3mf:
	$(PDF_PYTHON) common/check_print_3mf.py

check-hockeymon-battery-slot:
	$(RUN_BLENDER) \
		--python $(HOCKEYMON_CAMERA_CASE_DIR)/check_rear_battery_slot.py

$(HOCKEYMOM_CAM_CASE_KEYSTONE_TEST_COUPON_STL): $(HOCKEYMON_CAMERA_CASE_SOURCE) \
	$(MISSION1_DUMMY_SOURCE) $(FAN_PRESET_SOURCE)
	$(RM) $@
	$(RUN_BLENDER) --python-expr \
		"p='$<'; ns={'__name__':'make_stl','__file__':p}; exec(compile(open(p,'rb').read(),p,'exec'),ns); ns['EXPORT_STL']=True; ns['EXPORT_DIRECTORY']='$(CURDIR)/$(HOCKEYMON_CAMERA_CASE_DIR)'; ns['KEYSTONE_TEST_COUPON_STL_NAME']='$(notdir $@)'; ns['build_bottom_keystone_test_coupon']()"
	$(PDF_PYTHON) -c "from pathlib import Path; path=Path('$@'); assert path.is_file() and path.stat().st_size > 0, f'Missing Blender output: {path}'"

check-hockeymon-fan-cover:
	$(RUN_BLENDER) \
		--python $(HOCKEYMON_CAMERA_CASE_DIR)/check_streamlined_fan_cover.py

hockeymom-keystone-test-coupon: $(HOCKEYMOM_CAM_CASE_KEYSTONE_TEST_COUPON_STL)

clean: clean-flat-fan-cover clean-wrapping-fan-cover clean-horn \
	clean-mission1-dummy clean-mission1-field-case clean-dual-fan clean-fan-silencer clean-fan-case clean-hockeymom-cam-case \
	clean-hockeymon-small-camera-case \
	clean-hockeymon-sports-camera clean-dual-fan-dim-pdf clean-fan-case-dim-pdf \
	clean-mission1-field-case-dim-pdf clean-dim-pdf clean-hockeymon-small-camera-case-dim-pdf

clean-flat-fan-cover:
	$(RM) $(FLAT_FAN_COVER_STLS)

clean-wrapping-fan-cover:
	$(RM) $(WRAPPING_FAN_COVER_STLS)

clean-horn:
	$(RM) $(HORN_STLS)

clean-mission1-dummy:
	$(RM) $(MISSION1_DUMMY_STLS)

clean-mission1-field-case:
	$(RM) $(MISSION1_FIELD_CASE_OUTPUTS) $(MISSION1_FIELD_CASE_OBSOLETE_STLS)

clean-dual-fan:
	$(RM) $(DUAL_FAN_ALL_STLS) $(DUAL_FAN_OPTIONAL_STLS) $(DUAL_FAN_BUILD_SENTINEL)

clean-fan-silencer:
	$(RM) $(FAN_SILENCER_KNOWN_STLS) $(FAN_SILENCER_KNOWN_CROSS_SECTIONS) \
		$(FAN_SILENCER_KNOWN_MOUNTED_VIEWS) $(FAN_SILENCER_OBSOLETE_STLS)

clean-fan-case:
	$(RM) $(FAN_CASE_ALL_STLS)

clean-hockeymom-cam-case:
	$(RM) $(HOCKEYMOM_CAM_CASE_3MF) $(HOCKEYMOM_CAM_CASE_ALL_STLS) \
		$(HOCKEYMOM_CAM_CASE_OBSOLETE_STLS) \
		$(HOCKEYMOM_CAM_CASE_OBSOLETE_IMAGES)

clean-hockeymon-small-camera-case:
	$(RM) $(HOCKEYMON_SMALL_CAMERA_CASE_3MF) $(HOCKEYMON_SMALL_CAMERA_CASE_ALL_STLS) $(HOCKEYMON_SMALL_CAMERA_CASE_DIR)/hockeymon_small_camera_case_lid_logo_inlay.stl

clean-dual-fan-dim-pdf:
	$(RM) $(DUAL_FAN_DIMENSION_PDF)

clean-dim-pdf:
	$(RM) $(DIMENSION_PDF) $(HOCKEYMOM_CAM_CASE_OBSOLETE_DIMENSION_PDFS)

clean-hockeymon-small-camera-case-dim-pdf:
	$(RM) $(SMALL_CAMERA_CASE_DIMENSION_PDF)

clean-fan-case-dim-pdf:
	$(RM) $(FAN_CASE_DIMENSION_PDF)

clean-mission1-field-case-dim-pdf:
	$(RM) $(MISSION1_FIELD_CASE_DIMENSION_PDF)

# Independent electronics project; keep it opt-in rather than extending camera builds.
DIY_LAPDOCK_DIR := diy-lapdock
DIY_LAPDOCK_GENERATED := $(DIY_LAPDOCK_DIR)/generated
DIY_LAPDOCK_PARTS := base_shell_left base_shell_right keyboard_deck_left keyboard_deck_right \
	base_splice_front base_splice_rear lid_shell_left lid_shell_right display_bezel_left \
	display_bezel_right lid_splice_front lid_splice_rear lid_stay_left lid_stay_right fastener_fit_coupon
DIY_LAPDOCK_OUTPUTS := $(addprefix $(DIY_LAPDOCK_GENERATED)/,$(addsuffix .stl,$(DIY_LAPDOCK_PARTS))) \
	$(DIY_LAPDOCK_GENERATED)/diy_lapdock.3mf $(DIY_LAPDOCK_GENERATED)/diy_lapdock.blend \
	$(DIY_LAPDOCK_GENERATED)/build_report.json $(DIY_LAPDOCK_GENERATED)/assembly_open.png \
	$(DIY_LAPDOCK_GENERATED)/assembly_closed.png

.PHONY: diy-lapdock check-diy-lapdock diy-lapdock-plate-overview
diy-lapdock: $(DIY_LAPDOCK_OUTPUTS) diy-lapdock-plate-overview check-diy-lapdock

$(DIY_LAPDOCK_OUTPUTS) &: $(DIY_LAPDOCK_DIR)/diy_lapdock_blender.py common/print_3mf.py
	$(RUN_BLENDER) --python $< -- --render

check-diy-lapdock: $(DIY_LAPDOCK_OUTPUTS)
	$(RUN_BLENDER) --python $(DIY_LAPDOCK_DIR)/check_lapdock.py

diy-lapdock-plate-overview: $(DIY_LAPDOCK_GENERATED)/plate_overview.png

$(DIY_LAPDOCK_GENERATED)/plate_overview.png: $(DIY_LAPDOCK_GENERATED)/diy_lapdock.3mf \
	$(DIY_LAPDOCK_DIR)/render_plate_overview.py $(MISSION1_FIELD_CASE_PLATE_RENDER_SOURCE)
	$(RUN_BLENDER) --python $(DIY_LAPDOCK_DIR)/render_plate_overview.py
