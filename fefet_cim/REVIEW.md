# Editorial assessment: Q1 suitability

**Manuscript.** *From Polarization Kinetics to TOPS/W: A Physics-Calibrated,
Device-to-Algorithm Co-Design Study of FeFET Compute-in-Memory.*
15 pp., 8 sections, 25 references, simulation-only.

**Basis of this assessment.** The modelling chain was reimplemented
independently from the equations in the manuscript and executed end to end
(`README.md`); the macro layer is a real ngspice-42 run on a generated netlist.
Quantitative agreement is tabulated in `results/REPRODUCTION.md`. Findings
below are labelled **M** (substantive), **R** (reproducibility) and **m**
(minor).

---

## 1. Recommendation

| Venue class | Decision |
|---|---|
| IEEE TED, IEEE EDL, Nature Electronics, Nature BME | **Reject** in present form |
| IEEE TCAS-I, IEEE TVLSI, IEEE JETCAS, IEEE J-XCDC (all Q1) | **Major revision** |
| Elsevier *Microelectronics J.*, *Solid-State Electronics* | **Major revision** |

**Short answer to the question asked: not suitable for Q1 publication as it
stands, but it is a plausible Q1 paper after major revision — at a
circuits-and-systems venue, not a device-physics venue.**

The discriminator is not quality of execution, which is high. It is that every
device-physics claim rests on a surrogate dataset the authors generated
themselves. A device-physics venue will require measured $P$–$V$, PUND and
retention data; no amount of internal consistency substitutes for it. A
circuits/systems venue routinely accepts calibrated-model co-design studies,
and there the contribution is real — provided **M-2** through **M-7** are
corrected, because four of them are errors rather than limitations, and the
manuscript's own limitations section does not cover them.

---

## 2. What the paper gets right

These reproduced cleanly and are worth keeping in any revision.

* **The framing.** The stratification critique of the FeFET CIM literature
  (device papers report loops, circuit papers assume two conductances, system
  papers report TOPS/W from untraceable behavioural models) is accurate and the
  paper is right that the intermediate quantities are usually assumed rather
  than derived. This is a genuine gap.
* **The exact effective-time integration of the KAI law.** Inverting
  $p(t)=1-\exp[-(t/\tau)^\beta]$ for $t_{\mathrm{eff}}=\tau[-\ln(1-x)]^{1/\beta}$
  and advancing in closed form is the correct way to span
  $\tau\in[10^{-10},10^{12}]\,$s in one framework. It is unconditionally stable
  and it is what makes a single model cover a 10 ns write and a 10 yr
  extrapolation. This is a real methodological contribution and is currently
  underclaimed — it is buried in Sec. II-A.
* **The Eq. (10) write/retention bound.** Reproduced closely: required
  $E_w/E_{dep}$ is **8.71** at $\alpha=1$ (paper 9.3) and **2.38** at
  $\alpha=2.5$ (paper 2.45). The conclusion that $\alpha\gtrsim2.5$ is a
  *requirement* rather than a fitted outcome is sound and is the strongest
  single result in the paper.
* **Depolarization self-limitation.** Stabilised $P_r$ reproduces at
  **3.4–9.9 $\mu$C/cm²** out of $P_{sw}=15.5$ $\mu$C/cm² (paper: 3–6), and the
  memory window is indeed set by $\Delta(P+\sigma_{it})$ rather than by $2P_r$.
  $V_{IL}$ to screen the full $P_{sw}$ through a 0.8 nm IL reproduces at
  **3.62 V** (paper $\approx$3.5 V).
* **The capacitive-divider argument.** $\kappa=dV_{MOS}/dV_G$ swings
  **0.934 → 0.393** (paper 0.93 → 0.43), and the affine constant-$n$ control
  leaves 13 % of swing in error. Compact models that lump the divider into a
  fixed threshold offset are indeed restricted to a narrow bias window.
* **The shared-source-line mechanism.** Confirmed in ngspice: compression is
  superlinear in Hamming weight because the SL return is common. INL at 128
  rows reproduces at **0.67 LSB** (paper 0.720).
* **Scatter dominates IR drop.** Confirmed and in fact stronger here:
  **0.472 LSB rms** from threshold scatter against **0.058 LSB** from IR drop
  (8×; paper reports 2.5×).
* **ADC dominates energy.** Confirmed at **80.4 %** (paper 84 %), and the
  energy breakdown for the reshaped cell reproduces almost exactly — bit line
  **0.0802 fJ** (paper 0.083), total **1.865 fJ** (paper 1.781), **1073 TOPS/W**
  (paper 1123).
* **Retention is recoverable by one global trim.** Confirmed: 97.22 % restored
  from 81.85 %. See **m-3** — the reproduction sharpens the mechanism.

---

## 3. Substantive findings

### M-1 — No experimental validation (declared, but the framing overreaches)

The authors state this in Sec. VII-C, which is to their credit. The problem is
that the abstract and Sec. I do not carry the qualification. "All seven
ferroelectric parameters are recovered to within 2.7 %" reads as a statement
about HZO; it is a statement about the optimiser's ability to invert a model
the authors also wrote. A cross-model test (stochastic KMC → deterministic
mean-field) is a genuine and non-trivial identification problem and should be
presented as such — as **validation of the extraction flow**, not of the
physics.

*Required:* qualify the abstract explicitly, and move "no fabricated device was
measured" out of a footnote into the abstract.

### M-2 — The held-out NRMSE of 0.52 % is below the reference model's own stochastic floor

This is checkable and it fails. Two *independent realisations of the same
4096-hysteron reference* were generated and compared:

| Comparison | NRMSE (of $2P_{sw}$) |
|---|---|
| 4096-hysteron realisation vs. 262144-hysteron reference | 0.65 – 0.68 % |
| held-out family, two independent 4096-hysteron datasets | **0.63 %** |
| declared additive bench noise, $0.9\%\,P_{sw}$, alone | 0.45 % |
| quadrature floor | $\approx$ **0.78 %** |

A binomial argument gives the same answer: for $N=4096$ hysterons,
$\sigma_{\langle m\rangle}=\sqrt{1-\langle m\rangle^2}/\sqrt{N}\le 1/64$, so
$\sigma_P \le P_{sw}/64$, i.e. 0.78 % of $2P_{sw}$ in the switching region.

No identified model can score below this against a single realisation without
fitting the realisation's noise. This reproduction reaches **0.93 %**, i.e.
$1.47\times$ the measured floor, which is about what a correctly specified
model should achieve. The reported 0.52 % is $0.83\times$ the floor.

The most likely benign explanation is the normalisation denominator: if the
NRMSE is normalised to the full measured $D$ swing
$2(P_{sw}+\varepsilon_0\varepsilon_{FE}E_{max})=0.522$ C/m² rather than to
$2P_{sw}=0.310$ C/m², then 0.52 % becomes 0.87 % on the stated basis — which is
consistent with this reproduction and above the floor.

*Required:* state the normalisation denominator; report the irreducible
stochastic floor alongside the fit error; state how many realisations or cycles
were averaged. Without the floor, the held-out NRMSE is not interpretable, and
it is currently the single headline number for the whole calibration.

### M-3 — Table I reports marginal errors on an ill-conditioned ridge, with no uncertainty

$(\tau_0, E_{a0}, \alpha)$ enter only through

$$\tau(E)=\tau_0\exp\!\big[(E_{a0}/E)^{\alpha}\big]$$

and are strongly correlated over any finite field window. Measured at the
solution: $\mathrm{cond}(J^{\mathsf T}J)=4.5\times10^{4}$, with a formal
$1\sigma$ on $\ln\tau_0$ of **0.036**. The observed recovery error here is
**0.277**, i.e. **7.7$\sigma$** — a systematic bias from correlated residuals,
not a statement about fit quality. Meanwhile the quantity that is actually
identified, $\tau(E)$ over the fitted window 1.2–3.0 MV/cm, is matched to
**7.0 % rms** despite the 28 % error in $\tau_0$.

Singling out the attempt time as "excepting the attempt time, 11.8 %" therefore
communicates the opposite of what is true: $\tau_0$ is not worse-fitted, it is
the projection of the flat direction of $J^{\mathsf T}J$.

*Required:* report the parameter correlation matrix and confidence intervals,
and report the agreement of $\tau(E)$ over the fitted field window. A table of
marginal errors without conditioning is not evidence of identification.

### M-4 — Eq. (11) is structurally monotone and fails for the HVT state

$$V_{MOS}=v_0+\kappa_{hi}V_G-\Delta\kappa\,w\ln\!\big[1+e^{(V_G-V_k)/w}\big]
\;\Rightarrow\;
\frac{dV_{MOS}}{dV_G}=\kappa_{hi}-\Delta\kappa\,\sigma\!\Big(\frac{V_G-V_k}{w}\Big)$$

which is **monotonically decreasing in $V_G$ by construction**. That is correct
for a cell already in depletion at $V_G=0$ — the LVT state — but the HVT state
passes through accumulation first, where $C_{MOS}$ is large and $\kappa$ is
therefore *small*, rises through depletion, and only then falls as the channel
inverts. Measured here:

| State | $\kappa$ trajectory | Eq. (11) rms |
|---|---|---|
| LVT | 0.934 → 0.393 (monotone) | 3.81 mV |
| HVT | 0.407 → **0.918** → 0.422 (non-monotone) | **55.4 mV** |

The quoted 1.45 mV must therefore be the LVT state and/or a restricted bias
window — which is exactly the objection the paper raises against refs. [13] and
[16] in the same paragraph.

*Fix supplied.* Adding one accumulation-side softplus,

$$V_{MOS}=v_0+\kappa_{lo}V_G
+\Delta\kappa_a w_a\ln\!\big[1+e^{(V_G-V_a)/w_a}\big]
-\Delta\kappa_i w_i\ln\!\big[1+e^{(V_G-V_i)/w_i}\big]$$

(three extra parameters, same closed form and same analytic derivative) reduces
the HVT residual from 55.4 mV to **1.51 mV**, a 37× improvement, and leaves the
SPICE cell exact to $10^{-6}$ relative. Implemented in `fefet/mor.py::fit2`.

*Required:* state the bias window and polarization state for the 1.45 mV
figure, or adopt the extension.

### M-5 — The "depolarization catastrophe" is stated more strongly than the paper's own results support, and is not reproducible

Sec. II-B: *"An MFIS FeFET without interfacial charge compensation cannot
retain polarization at all, independent of the ferroelectric material
quality."*
Sec. IV-A: *"back-switching proceeds until $E_{FE}$ falls to the level where
$\tau(E)$ exceeds the observation window."*

The second sentence describes self-limitation, and self-limitation is precisely
the mechanism that prevents the first. Reproduced with the trap ensemble
ablated:

| | MW (1 s) | stabilised $P_r$ |
|---|---|---|
| with traps | 1.96 V | 3.4 / 9.9 $\mu$C/cm² |
| traps removed | **2.48 V** | 2.0 / 4.5 $\mu$C/cm² |

The trap ensemble **reduces** the window by 21 % here, because trapped charge
partially compensates the polarization as seen by the channel. This is the
picture supported by refs. [14] and [15]. What is *not* reproduced is that
interfacial trapping is *required* for retention.

The sign of this effect depends on trap parameters the manuscript does not
publish (**R-3**): sweeping $s_{max}$ from 0 to 0.30 C/m² moves MW(1 s) from
2.586 V to 2.070 V monotonically, and moves the window closure non-monotonically
over 72 → 29 → 43 mV/decade.

*Required:* replace the absolute statement in Sec. II-B with the quantitative
one, publish the trap parameters, and show the ablation. As written, a stated
"hard constraint" is not supported by the paper's own Sec. IV-A.

### M-6 — The MAC-error figure is inconsistent with the paper's own $\sigma_{VT}$ and log-slope

With independent per-cell multipliers $\exp(-s\,\Delta V_T)$ and
$s\sigma_{VT}\ll1$, the differential MAC error of one column is

$$\epsilon_{MAC}\;[\mathrm{LSB}] \;=\; \sqrt{N_{on}}\;s\,\sigma_{VT},
\qquad N_{on}=R\cdot p_{act}\cdot p_{w\neq0}.$$

For the paper's 64-row tile with $p_{act}=1/2$ and ternary weights uniform on
$\{-1,0,+1\}$ ($p_{w\neq0}=2/3$), $N_{on}=21.3$, and with the paper's own
$s=13.49\,$V$^{-1}$ and $\sigma_{VT}=10.8\,$mV:

$$\epsilon_{MAC}=\sqrt{21.3}\times13.49\times0.0108=\mathbf{0.67\ LSB},$$

against the reported **0.242 LSB**. Reaching 0.242 LSB requires an
activation × non-zero density of $\approx4.3\%$, not 33 %.

This reproduction satisfies the same identity to 1 %: predicted 0.476 LSB,
ngspice-measured **0.472 LSB** ($s=8.66\,$V$^{-1}$, $\sigma_{VT}=11.9\,$mV).

The *conclusion* survives — scatter still dominates IR drop by 8× here — but
the printed numbers do not, and the 0.242 vs 0.095 LSB comparison is the whole
evidentiary basis for that conclusion.

*Required:* state the activation density and weight sparsity used for Fig. 12
and the Monte Carlo, or correct the figure.

### M-7 — The velocity-saturation argument in Sec. VI-A is backwards

Sec. VI-A: *"The longer channel also weakens velocity saturation, which is why
the current falls by more than the $W/L$ ratio alone."*

Velocity saturation *suppresses* current below the long-channel value. Relieving
it by lengthening the channel therefore *raises* the current relative to pure
$W/L$ scaling, so $I_{on}$ must fall by **less** than $W/L$, not more.
Measured over the same reshaping (200×200 nm → 60×667 nm at constant
0.040 $\mu$m²):

| | $W/L$ | $I_{on}$ |
|---|---|---|
| manuscript | ÷11 | ÷22 |
| this work | ÷11.1 | **÷8.3** |

The design conclusion is unaffected and is correct — $\sigma_{VT}$ is set by
$WL$, the current by $W/L$, and they can be chosen independently — but the
claimed 22× read-energy saving should be $\approx$8×, and the stated mechanism
must be removed or corrected.

### M-8 — Workload scale is below the threshold for a CIM accuracy claim

Declared in Sec. VII-C, but the consequence is understated. Both layers fit
inside a single tile, so the mapping never exercises the effects that dominate
real CIM accuracy: partial-sum accumulation across tiles, ADC re-referencing
between tiles, and activation re-quantisation at tile boundaries. The trends
(ADC resolution, the $\sigma_{VT}$ cliff, retention recalibration) are indeed
macro-transfer-function properties and should be robust — this reproduction
confirms all three — but "94.8 % against a 97.4 % FP32 baseline" is not a
result a Q1 reviewer will accept as a system claim on 1797 8×8 images.

*Required:* MNIST at minimum; a small CIFAR-10 CNN with multi-tile mapping
would make the system section defensible.

### M-9 — Omitted physics biases two of the three headline results

Gate leakage through the IL is omitted, which the authors state biases retention
optimistically by roughly 2× (57 mV/dec here 38 mV/dec, against 100–150 mV/dec
measured in the literature). Retention recalibration is one of the three
headline claims, so the optimistic bias propagates directly into it. Endurance
and wake-up/fatigue are absent, so no cycling claim is possible — which should
be said in the abstract, since a CIM weight memory that degrades at
$10^5$–$10^6$ cycles is a system-level constraint, not a footnote.

### M-10 — The electrostatics carry no short-channel degradation

In this reproduction — faithfully following the manuscript's 1-D MFIS
formulation — the 80×30 nm cell and the 200×200 nm cell return *identical*
memory window (2.131 V) and subthreshold swing (68.5 mV/dec); geometry enters
only through the channel current and through Pelgrom scaling of the spreads. A
real 30 nm FeFET has DIBL, $V_T$ roll-off and substantially degraded swing.
The $\sigma_{VT}=41$ mV attributed to the scaled cell is therefore a **floor**.
This strengthens the paper's qualitative conclusion and weakens its quantitative
one; both should be said.

---

## 4. Reproducibility findings

The manuscript's Reproducibility section names seven scripts but no source tree
accompanies the PDF. Independent reimplementation required choosing the
following, none of which is published:

| | Missing | Why it matters | Measured sensitivity |
|---|---|---|---|
| **R-1** | The source tree itself | Sec. "Reproducibility" names files that are not provided | — |
| **R-2** | Gate work function / flatband | The $V_T$ window *position* is not determined by any published parameter; $\phi_{ms}=-0.05$ V was needed to centre it | $V_T$ window shifts 1:1 with $\phi_{ms}$ |
| **R-3** | Trap parameters $s_{max}$, $E_{ref}$, $E_{fill}$, $\tau_{fill}$ | Eqs. (6)–(8) are unusable without them | MW(1 s) 2.586 → 2.070 V; closure 72 → 29 → 43 mV/dec; **sign of the trap effect flips** |
| **R-4** | Interconnect series resistance | Only the capacitances (2 fF, 0.2 fF per cell) are given | Compression and INL scale directly with $R_{seg}$ |
| **R-5** | Pulse-switching amplitudes | "five amplitudes" only; the field window sets the $(\tau_0,E_{a0},\alpha)$ conditioning of **M-3** | Directly controls Table I |
| **R-6** | Verilog-A compilation | Declared: no OpenVAF available | Module is structurally valid here but likewise uncompiled |

**R-6 addendum.** The claim in Sec. II-A that Eq. (3) is "directly portable to
Verilog-A" is true only in the effective-time form, not as the ODE. The
reformulation is the contribution and should be stated as such. A Verilog-A
module carrying per-domain state through `idt()` also needs its initialisation
and time-reference behaviour spelled out before a reader can compile it.

---

## 5. Minor points

* **m-1.** Abstract quotes 1.78 fJ and 94.8 % without the ADC FoM and
  rows-per-ADC attached, although Table IV shows a 9.1× spread across plausible
  assumptions and Sec. VI-D says so explicitly. Put the assumptions in the
  sentence.
* **m-2.** "$R^2 = 1.00000$" for the 8×8 transfer is reported and then
  immediately disclaimed in Sec. VII-B. Drop it; the informative number is the
  128-row INL, as the authors themselves say.
* **m-3.** *A correction that strengthens the paper.* Sec. VI-C attributes the
  retention recovery to "a single global recalibration of the ADC reference",
  but the surrounding text describes it as a gain error. These are not
  interchangeable. Measured here: trimming the **ADC reference** restores
  97.22 %; a post-ADC **digital gain** of the same magnitude restores
  **nothing** (81.85 %, i.e. the uncalibrated value), because a digital gain
  cannot recover resolution lost ahead of the converter. State that the trim
  must be on the reference.
* **m-4.** Sec. IV-C reports weak temperature acceleration as a physical
  result. In this reproduction MW(10 yr) is non-monotone in $T$
  (1.818 / 1.890 / 1.854 V at 300 / 358 / 398 K) because the *write* is also
  more effective at high $T$. Report $\Delta$MW between 1 s and 10 yr rather
  than the absolute 10 yr value, which confounds the two.
* **m-5.** $\beta\to1$ is presented as a consistency check, correctly. But the
  identified model with a log-normal $E_a$ population and $\beta=1$ is
  *exactly* the mean-field limit of the reference — the model is correctly
  specified, not merely consistent. Say so; it is a stronger claim.
* **m-6.** The single-pole compression law $I/(1+\gamma I)$ is quoted at 1.18 %
  residual. That holds only in the low-compression regime. Measured here:
  0.81 % residual at 5.2 % maximum compression (reshaped cell, 0.0196 LSB rms
  vs ngspice), degrading to 4.33 % residual at 26.4 % compression (0.0989 LSB
  rms). State the compression range over which $\gamma$ was fitted.
* **m-7.** Sec. IV-B's "the knee, not the plateau, is the correct operating
  point" needs a latency bound to be well posed. Minimising energy subject only
  to MW > 1 V puts the optimum at 2.5 V / 2.15 $\mu$s here; adding
  $t_p\le100$ ns moves it to 3.0 V / 100 ns.
* **m-8.** Ref. [23] (Murmann ADC survey) is cited as a URL with no access
  date; several IEEE venues will reject that.

---

## 6. Required revisions, in priority order

1. Correct **M-7** (velocity-saturation direction) and restate the read-energy
   saving as $\approx$8×.
2. Correct or substantiate **M-6** (MAC error) by stating activation density
   and weight sparsity.
3. Restate **M-5** (Sec. II-B) quantitatively and publish the trap parameters
   with the ablation (**R-3**).
4. Report the stochastic floor and the NRMSE normalisation (**M-2**).
5. Report conditioning and confidence intervals for Table I, and $\tau(E)$
   agreement (**M-3**).
6. State the bias window/state for the Eq. (11) residual, or adopt the two-knee
   form (**M-4**).
7. Release the source tree and the unpublished parameters (**R-1** – **R-5**).
8. Qualify the abstract as simulation-only (**M-1**) and attach the ADC
   assumptions to the efficiency claim (**m-1**).
9. Scale the workload to at least MNIST with multi-tile mapping (**M-8**).
10. Correct the recalibration mechanism to an ADC reference trim (**m-3**).

Items 1–8 are achievable without new simulation infrastructure. Item 9 requires
a training run. Substituting measured $P$–$V$/PUND/retention data for the
surrogate — which the authors correctly identify as "the single highest-value
extension of this work" — would lift the paper from a defensible
circuits-venue contribution to a strong IEEE TED candidate.
