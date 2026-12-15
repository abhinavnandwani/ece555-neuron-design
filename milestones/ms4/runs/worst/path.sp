* MS4 NEURON: 2 states, RVT FO4, VDD=0.9 V, 25 ps edges
.include "/srv/auto/apps-store/data/asap7PDK-2022/asap7PDK_r1p7/models/hspice/7nm_TT_160803.pm"
.include "NEURON.pex.netlist"
.temp 25
.option post=0 runlvl=5 accurate=1 delmax=.25p method=gear measdgt=8 numdgt=8 ingold=2
VVDD VDD 0 0.9
VVSS VSS 0 0
XDUT W0_0 X0_0 W0_1 X0_1 W1_0 X1_0 W1_1 X1_1 B_0 B_1 Z2 Z1 Z0 VSS VDD NEURON
VX0_1 X0_1 0 PWL(0 0.9
+ 4.000000000000e-10 0.9 4.250000000000e-10 0.0
+)
VX0_0 X0_0 0 PWL(0 0.9
+ 4.000000000000e-10 0.9 4.250000000000e-10 0.0
+)
VW0_1 W0_1 0 DC 0.0
VW0_0 W0_0 0 DC 0.9
VX1_1 X1_1 0 DC 0.9
VX1_0 X1_0 0 DC 0.9
VW1_1 W1_1 0 DC 0.0
VW1_0 W1_0 0 DC 0.0
VB_1 B_1 0 DC 0.0
VB_0 B_0 0 DC 0.9
* Four independent receiver inputs on each DUT output
.subckt FO4_INV A Y VP VN
MN Y A VN VN nmos_rvt L=20n W=54n nfin=2
MP Y A VP VP pmos_rvt L=20n W=81n nfin=3
.ends FO4_INV
XLOAD_Z2_0 Z2 recv_Z2_0 VDD VSS FO4_INV
XLOAD_Z2_1 Z2 recv_Z2_1 VDD VSS FO4_INV
XLOAD_Z2_2 Z2 recv_Z2_2 VDD VSS FO4_INV
XLOAD_Z2_3 Z2 recv_Z2_3 VDD VSS FO4_INV
XLOAD_Z1_0 Z1 recv_Z1_0 VDD VSS FO4_INV
XLOAD_Z1_1 Z1 recv_Z1_1 VDD VSS FO4_INV
XLOAD_Z1_2 Z1 recv_Z1_2 VDD VSS FO4_INV
XLOAD_Z1_3 Z1 recv_Z1_3 VDD VSS FO4_INV
XLOAD_Z0_0 Z0 recv_Z0_0 VDD VSS FO4_INV
XLOAD_Z0_1 Z0 recv_Z0_1 VDD VSS FO4_INV
XLOAD_Z0_2 Z0 recv_Z0_2 VDD VSS FO4_INV
XLOAD_Z0_3 Z0 recv_Z0_3 VDD VSS FO4_INV
.measure tran s0000_z2 FIND v(Z2) AT=3.600000000000e-10
.measure tran s0000_z1 FIND v(Z1) AT=3.600000000000e-10
.measure tran s0000_z0 FIND v(Z0) AT=3.600000000000e-10
.measure tran s0001_z2 FIND v(Z2) AT=7.600000000000e-10
.measure tran s0001_z1 FIND v(Z1) AT=7.600000000000e-10
.measure tran s0001_z0 FIND v(Z0) AT=7.600000000000e-10
.print tran v(X0_1) v(X0_0) v(W0_1) v(W0_0) v(X1_1) v(X1_0) v(W1_1) v(W1_0) v(B_1) v(B_0) v(Z2) v(Z1) v(Z0)
.print tran v(XDUT.N_M47_g) v(XDUT.N_M71_g) v(XDUT.N_M46_g) v(XDUT.N_M70_g) v(XDUT.N_M57_g) v(XDUT.N_M108_g) v(XDUT.N_M81_g) v(XDUT.N_M93_g) v(XDUT.N_M109_g) v(XDUT.N_M107_g)
.measure tran tp_worst TRIG v(X0_0) VAL=0.45 FALL=1 TD=399p
+ TARG v(Z0) VAL=0.45 RISE=1 TD=399p
.tran .25p 8.000000000000e-10
.end
