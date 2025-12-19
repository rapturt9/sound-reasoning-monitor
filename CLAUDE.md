1. Make tasks as fast as possible: run multiple subagents in parallel and do parallel web seraches when appropriate.
2. Do not run long running tasks without my explicit permission.
3. Always do quick smoke tests and rubber duck debugging before passing to me to execute so we can find errors before execution. You should run short running tests to verify it works end to end, eg (python test_forecast_v2.py -n 1 --model haiku --graph --max-turns 1 --max-monitor-iterations 1, which is a fast test that should take less than 1 minute to run and verify it works end to end, without any errors).
4. Code should be clean and extremely modular so file sizes are small and easy to understand while code is shared as much as possible between configurations.
