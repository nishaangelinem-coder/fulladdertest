# ============================================================
# Cadence Genus Synthesis Script - Full Adder
# Tool   : Cadence Genus Synthesis Solution
# Usage  : genus -batch -f genus_syn.tcl -log genus.log
#
# Technology nodes supported:
#   18nm  -> FreePDK18 or similar
#   45nm  -> FreePDK45 (nangate45 / OSU45)
#   90nm  -> TSMC90 / OSU090
#   180nm -> TSMC180 / OSU018
#
# Set the variable TECH_NODE before running:
#   genus -batch -f genus_syn.tcl -log genus.log
#   (edit TECH_NODE below or pass via -define)
# ============================================================

# ============================================================
# USER SETTINGS - Edit for your environment
# ============================================================
set TECH_NODE    "45nm"     ;# Options: 18nm 45nm 90nm 180nm

# Map node to PDK library path and clock period
switch $TECH_NODE {
    "18nm" {
        set LIB_PATH  "/pdk/18nm/lib/typical.lib"
        set LEF_PATH  "/pdk/18nm/lef/tech.lef"
        set PERIOD    0.20
    }
    "45nm" {
        set LIB_PATH  "/pdk/NangateOpenCellLibrary_PDKv1_3_v2010_12/Front_End/Liberty/NangateOpenCellLibrary_typical.lib"
        set LEF_PATH  "/pdk/NangateOpenCellLibrary_PDKv1_3_v2010_12/Back_End/lef/NangateOpenCellLibrary.tech.lef"
        set PERIOD    0.50
    }
    "90nm" {
        set LIB_PATH  "/pdk/90nm/lib/typical.lib"
        set LEF_PATH  "/pdk/90nm/lef/tech.lef"
        set PERIOD    1.00
    }
    "180nm" {
        set LIB_PATH  "/pdk/180nm/lib/typical.lib"
        set LEF_PATH  "/pdk/180nm/lef/tech.lef"
        set PERIOD    2.00
    }
    default {
        error "Unknown TECH_NODE: $TECH_NODE. Use 18nm/45nm/90nm/180nm"
    }
}

set DESIGN_NAME "full_adder"
set RTL_FILE    "../rtl/full_adder.sv"
set OUT_DIR     "../reports/${TECH_NODE}"

# ============================================================
# 1. SETUP
# ============================================================
puts "\n=========================================="
puts " Cadence Genus - Full Adder Synthesis"
puts " Technology : $TECH_NODE"
puts " Clock Period: ${PERIOD} ns"
puts "==========================================\n"

set_db init_lib_search_path [file dirname $LIB_PATH]
read_libs $LIB_PATH

# ============================================================
# 2. READ RTL
# ============================================================
read_hdl -sv $RTL_FILE

# Elaborate and set top-level
elaborate $DESIGN_NAME
current_design $DESIGN_NAME

# ============================================================
# 3. TIMING CONSTRAINTS
# ============================================================
# Create a virtual clock for combinational path analysis
create_clock -name virtual_clk -period $PERIOD

set_input_delay  -clock virtual_clk [expr $PERIOD * 0.3] [get_ports {a b cin}]
set_output_delay -clock virtual_clk [expr $PERIOD * 0.3] [get_ports {sum cout}]

set_driving_cell -lib_cell BUF_X1 [get_ports {a b cin}]
set_load 0.01 [get_ports {sum cout}]

# ============================================================
# 4. SYNTHESIS
# ============================================================
set_db syn_generic_effort   medium
set_db syn_map_effort       high
set_db syn_opt_effort       high

syn_generic
syn_map
syn_opt

# ============================================================
# 5. REPORTS - Power, Area, Timing
# ============================================================
file mkdir $OUT_DIR

# Timing report (Critical path delay)
report_timing \
    -max_paths 5 \
    > ${OUT_DIR}/timing_report.rpt

# Power report (dynamic + leakage)
report_power \
    > ${OUT_DIR}/power_report.rpt

# Area report (combinational area in um^2)
report_area \
    > ${OUT_DIR}/area_report.rpt

# Cell usage
report_cell \
    > ${OUT_DIR}/cell_report.rpt

# QoR Summary
report_qor \
    > ${OUT_DIR}/qor_summary.rpt

# ============================================================
# 6. WRITE OUTPUTS
# ============================================================
write_netlist \
    -pg \
    > ${OUT_DIR}/${DESIGN_NAME}_netlist.v

write_sdf \
    -version 3.0 \
    > ${OUT_DIR}/${DESIGN_NAME}.sdf

write_sdc \
    > ${OUT_DIR}/${DESIGN_NAME}.sdc

puts "\n=========================================="
puts " Synthesis COMPLETE for $TECH_NODE"
puts " Reports in: $OUT_DIR"
puts "==========================================\n"
