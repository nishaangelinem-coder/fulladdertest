# ============================================================
# SDC Constraints for Full Adder
# Adjust clock period per technology node:
#   18nm  -> 0.2 ns  (5 GHz)
#   45nm  -> 0.5 ns  (2 GHz)
#   90nm  -> 1.0 ns  (1 GHz)
#   180nm -> 2.0 ns  (500 MHz)
# ============================================================

# -- Clock Definition --
# (Full adder is combinational; clock used only for timing analysis)
create_clock -name virtual_clk -period $PERIOD

# -- Input/Output delays (30% of period) --
set_input_delay  -clock virtual_clk [expr $PERIOD * 0.3] [get_ports {a b cin}]
set_output_delay -clock virtual_clk [expr $PERIOD * 0.3] [get_ports {sum cout}]

# -- Driving cell and load --
set_driving_cell -lib_cell INVX1 [get_ports {a b cin}]
set_load         [load_of [get_lib_pin "*/INVX1/A"]] [get_ports {sum cout}]

# -- Operating conditions --
set_operating_conditions -max [get_operating_conditions WORST]
set_operating_conditions -min [get_operating_conditions BEST]

# -- Wire load model (optional for flat modules) --
set_wire_load_mode top
