# Task 10: README, CLI, and User Documentation

**Status**: ✅ Complete  
**Depends on**: Tasks 01-09 (all prior tasks)  
**Traceable to**: `vision.md` - Purpose and Success Criteria

---

## Goal

Create comprehensive README, command-line interface, and user documentation for running the simulator.

---

## Inputs

- All implemented modules (Tasks 01-09)
- Frozen specifications
- Demo data generator (Task 09)

---

## Outputs

### Main CLI: `simulator/run_simulation.py`

```bash
# Usage example
python run_simulation.py \
  --input-dir data/inputs/demo \
  --output-dir data/outputs/sim_001 \
  --config config.yaml
```

**CLI Features**:
- Load input CSVs from specified directory
- Run full simulation
- Generate all output CSVs
- Report success/failure with clear messages
- Show summary statistics
- Support `--help`, `--version`, `--verbose` flags

### README.md

**Sections**:
1. **Overview**: What is this simulator, why it exists
2. **Installation**: Dependencies, setup instructions
3. **Quick Start**: Generate demo data and run simulation
4. **Input Requirements**: CSV schemas with examples
5. **Output Files**: CSV schemas with examples
6. **Usage**: Detailed CLI documentation
7. **Algorithm**: High-level description of simulation steps
8. **Validation**: How supply conservation and budget constraints work
9. **Testing**: How to run tests
10. **Troubleshooting**: Common errors and solutions
11. **References**: Links to OpenSpec documentation

### Configuration File: `config.yaml`

```yaml
simulation:
  name: "demo_simulation_001"
  description: "Auction-based allocation test"
  
inputs:
  directory: "data/inputs/demo"
  
outputs:
  directory: "data/outputs/sim_001"
  
logging:
  level: "INFO"
  file: "simulation.log"
```

---

## Acceptance Checks

### CLI Functionality
- [ ] CLI loads inputs from specified directory
- [ ] CLI runs full simulation end-to-end
- [ ] CLI generates all 4 output CSVs
- [ ] CLI reports success or failure clearly
- [ ] CLI shows summary: total impressions, users, categories, buckets
- [ ] CLI supports `--help` (shows usage)
- [ ] CLI supports `--version` (shows version)
- [ ] CLI supports `--verbose` (enables DEBUG logging)
- [ ] CLI validates inputs before running (fail fast)
- [ ] CLI exit codes: 0 for success, non-zero for failure

### README Quality
- [ ] Clear overview and purpose statement
- [ ] Installation instructions work (copy-paste ready)
- [ ] Quick start example runs successfully
- [ ] Input schemas documented with examples
- [ ] Output schemas documented with examples
- [ ] Algorithm steps explained at high level
- [ ] Troubleshooting section covers common errors
- [ ] Links to OpenSpec documentation included

### Configuration
- [ ] Config file supports all runtime parameters
- [ ] Config file uses clear naming
- [ ] Config file includes comments/documentation
- [ ] Config file validation before simulation

### Documentation
- [ ] Architecture diagram (text-based or image)
- [ ] Data flow diagram (inputs → simulation → outputs)
- [ ] Example walkthrough with demo data
- [ ] Glossary reference (link to GLOSSARY.md)

### User Experience
- [ ] New user can run simulation within 5 minutes (from README)
- [ ] Error messages are actionable (tell user what to fix)
- [ ] Progress indicators during long-running simulation
- [ ] Summary statistics meaningful and easy to interpret

### Testing
- [ ] Integration test: run CLI with demo data end-to-end
- [ ] Integration test: verify all outputs generated
- [ ] Integration test: verify exit codes correct
- [ ] Integration test: verify error handling (invalid inputs)

**Maps to**:
- Vision.md: Purpose, Success Criteria, Next Steps
- All AC requirements: Full simulation capability

---

## Changed Files Expectation

**New files**:
- `simulator/run_simulation.py` (~200 lines, main CLI)
- `simulator/config.yaml` (~30 lines, config template)
- `simulator/README.md` (~500 lines, comprehensive docs)
- `simulator/ARCHITECTURE.md` (~200 lines, technical architecture)
- `simulator/tests/test_cli.py` (~150 lines, CLI tests)

**Modified files**:
- `simulator/README.md` (if placeholder exists, replace with full version)

---

## Notes

- **User-first documentation**: Assume user has never seen the simulator
- README should be comprehensive but scannable
- CLI should be intuitive (sensible defaults, clear flags)
- Error messages should guide user to solution
- Include links to frozen specs for reference
- Example configuration should work out-of-box with demo data

---

## Final Checklist

After this task, the simulator should be:
- [ ] Fully functional end-to-end
- [ ] Well-documented
- [ ] Easy to use (clear CLI)
- [ ] Easy to test (demo data available)
- [ ] Ready for validation with real historical data
- [ ] Ready for stakeholder review

---

## Success Criteria

The simulator is complete when:
1. A new user can follow README and run simulation in <5 minutes
2. All 30+ acceptance criteria from requirements.md are met
3. All unit and integration tests pass
4. CLI runs successfully with demo data
5. All 4 output CSVs generated correctly
6. Supply conservation validated (delta = 0)
7. Budget constraints validated (no violations)
8. Determinism verified (same inputs → same outputs)

