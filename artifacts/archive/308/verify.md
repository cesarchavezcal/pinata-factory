# Verify #308

python3 -m unittest tests.test_global_factory_setup.TestGlobalFactorySetup.test_setup_links_command_and_leaves_project_untouched tests.test_global_factory_setup.TestGlobalFactorySetup.test_update_uses_recorded_checkout_and_stops_when_dirty tests.test_global_factory_setup.TestGlobalFactorySetup.test_unknown_factory_command_exits tests.test_global_factory_setup.TestGlobalFactorySetup.test_link_notice_when_bin_dir_is_off_path

Ran 4 tests. OK.

setup links ~/.local/bin/factory at the recorded checkout and leaves the project directory unchanged.
update calls git status then git pull --ff-only in that checkout, then apply_update.
A dirty checkout returns 1 and does not call apply_update.
Unknown command returns 2.
Off-PATH bin dir returns the export line.
