// ============================================================
// SimVision Wave Configuration Script
// Open with: simvision -input waves.sv
// ============================================================

database open -shm waves.shm
database record -signals {tb_full_adder.a tb_full_adder.b tb_full_adder.cin
                           tb_full_adder.sum tb_full_adder.cout}

waveform create -name "Full Adder Signals"
waveform add -signals {
    tb_full_adder.a
    tb_full_adder.b
    tb_full_adder.cin
    tb_full_adder.sum
    tb_full_adder.cout
}

waveform update
