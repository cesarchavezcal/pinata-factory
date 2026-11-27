# Verify #310

python3 -m unittest tests.test_global_factory_setup.TestGlobalFactorySetup.test_factory_use_registers_project_and_keeps_existing_contract

Ran 1 test. OK.

factory use writes .factory.yml and AGENTS.md, registers the path, creates no .agents directory, and leaves an existing contract unchanged.
