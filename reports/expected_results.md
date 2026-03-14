# Full Adder - Expected PPA Results Across Technology Nodes

## Summary Table

| Technology | Delay (ps) | Dynamic Power (µW) | Leakage Power (nW) | Cell Area (µm²) | Cells Used       |
|------------|------------|--------------------|--------------------|-----------------|------------------|
| **18nm**   | 10–15      | 0.10–0.25          | 0.05–0.15          | 0.25–0.45       | XOR2, AND2, OR2  |
| **45nm**   | 25–35      | 0.80–1.50          | 1–5                | 1.8–2.5         | XOR2, AND2, OR2  |
| **90nm**   | 50–65      | 3.5–6.0            | 8–20               | 7.0–10.0        | XOR2, AND2, OR2  |
| **180nm**  | 100–130    | 14–22              | 40–80              | 28–38           | XOR2, AND2, OR2  |

---

## Key Observations

### Delay Scaling
- Delay roughly **halves** with each technology generation (2x node shrink).
- 18nm is ~9–10x faster than 180nm due to shorter gate lengths and lower Vdd.
- Full adder critical path: `cin → sum` (two XOR gates in series).

### Power Scaling
- Dynamic power ∝ C·V²·f — capacitance and Vdd both reduce with scaling.
- 18nm draws ~100x less dynamic power than 180nm at the same frequency.
- Leakage power **increases** with scaling (more subthreshold leakage at lower Vth).

### Area Scaling
- Cell area shrinks ~4–9x per node due to lithographic reduction.
- 18nm is ~80–90x smaller than 180nm for identical logic.

---

## Technology Node Comparison Details

### 18nm (FinFET)
- Vdd: ~0.7–0.8 V
- Gate length: ~7–10 nm effective
- Architecture: FinFET (multi-gate)
- Best speed and energy efficiency

### 45nm (Bulk CMOS / SOI)
- Vdd: ~1.0–1.1 V
- Gate length: ~35–40 nm effective
- Architecture: Bulk CMOS or SOI

### 90nm (Bulk CMOS)
- Vdd: ~1.0–1.2 V
- Gate length: ~65–75 nm effective
- Architecture: Bulk CMOS

### 180nm (Bulk CMOS)
- Vdd: ~1.8 V
- Gate length: ~150–180 nm effective
- Architecture: Bulk CMOS
- Lowest leakage, largest area, slowest

---

## Full Adder Logic Equations

```
sum  = a ⊕ b ⊕ cin
cout = (a·b) + (b·cin) + (a·cin)
```

### Standard Cell Mapping (typical)
```
sum  → XOR2(XOR2(a, b), cin)    → 2 gates, 2 XOR delays
cout → OR3(AND2(a,b), AND2(b,cin), AND2(a,cin))  → 2 levels
```

### Critical Path
- `cin → sum`: 2 × XOR gate delay (longest path)
- `a   → cout`: 2 levels (AND + OR)

---

## Running the Flow

### 1. Functional Simulation (Cadence Xcelium)
```bash
cd sim/
xrun -sv ../rtl/full_adder.sv ../tb/tb_full_adder.sv \
     -top tb_full_adder -access +rwc -timescale 1ns/1ps
```

### 2. Synthesis - Single Node (Cadence Genus)
```bash
cd syn/
# Edit TECH_NODE in genus_syn.tcl, then:
genus -batch -f genus_syn.tcl -log genus.log
```

### 3. Synthesis - All Nodes
```bash
cd syn/
chmod +x run_all_nodes.sh && ./run_all_nodes.sh
```

### 4. Parse and Display Results
```bash
cd syn/
python3 parse_results.py
```

---

## File Structure

```
fulladder_cadence/
├── rtl/
│   └── full_adder.sv          ← RTL design
├── tb/
│   └── tb_full_adder.sv       ← Testbench (8 test vectors)
├── sim/
│   ├── run_sim.sh             ← Xcelium simulation script
│   ├── run_sim.tcl            ← TCL version
│   └── waves.sv               ← SimVision wave config
├── syn/
│   ├── genus_syn.tcl          ← Genus synthesis (all nodes)
│   ├── constraints.sdc        ← SDC timing constraints
│   ├── run_all_nodes.sh       ← Batch synthesis script
│   └── parse_results.py       ← Results parser/table printer
└── reports/
    ├── 18nm/                  ← timing/power/area reports
    ├── 45nm/
    ├── 90nm/
    └── 180nm/
```
