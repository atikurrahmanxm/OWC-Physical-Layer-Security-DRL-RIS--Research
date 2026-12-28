# Fixed vs. Joint Optical RIS and Friendly Jamming Control in Secure Visible Light Communication: An Empirical Training-Budget Study

**Authors:** Mahidul Ahasan, Atikur Rahman, Md Amit Hasan Robi, and Md Samiur Rahman Tanim  
*Department of Computer Science & Engineering, Assam down town University, Guwahati 781026, Assam, India*  
**Project Guide:** Dr. Rima Deka, Assistant Professor, Faculty of Computer Science & Engineering, Assam down town University  

*(Author ordering and correspondence details are provisional pending final coauthor approval.)*

---

## Abstract

Optical reconfigurable intelligent surfaces (RIS) can reshape indoor visible light communication (VLC) propagation, yet integrating discrete RIS mirror-state selection into a deep reinforcement learning friendly-jamming (DRL-FJ) controller substantially expands the action space. We investigate whether increased training budgets allow a joint RIS/FJ controller to outperform fixed receiver-aligned reflection when network capacity and physical parameters are held strictly invariant. Extending an established convolutional neural network and differentiable neural dictionary (CNN--DND) DRL-FJ simulator with a six-facet specular optical RIS, we evaluate three schemes: no RIS (625 jammer actions), fixed Alice-to-Bob alignment ($q=1$, 625 actions), and joint control over 625 jammer vectors and five mirror configurations (3,125 actions). Across 90 matched runs (three schemes, ten random seeds, and budgets of 2,000, 5,000, and 10,000 slots) followed by 1,000-slot frozen policy evaluations, joint-minus-fixed utility at 10,000 slots is $+0.0183$ (95\% CI $[-0.1677, 0.2043]$, $p=0.8289$), while mean secrecy metrics are 1.5656 bps/Hz for fixed RIS and 1.4839 bps/Hz for joint control ($p=0.4182$). Full-family 18-contrast Holm adjustments confirm that secondary contrasts against no RIS depend on multiplicity treatment (fixed secrecy Holm-$t$ $p=0.0696$; joint utility Holm-$t$ $p=0.3166$). Exhaustive grid enumeration proves that $q=1$ achieves the nominal finite-grid ceiling for both utility ($0.9959$) and secrecy ($1.8413$ bps/Hz), whereas joint control visits only 9.11\% of its action set at 10,000 slots. Zero-shot evaluations across four altered geometries yield utility gaps of 0.76 to 1.83 without retraining, and an independent current-domain 4-PAM diagnostic confirms QoS-feasible positive secrecy (1.65--1.73 bits/channel use) at 20--30 dB reference SNR alongside zero secrecy under receiver colocation. Within the tested budgets and stationary geometry, joint discrete control offers no statistically established advantage over fixed alignment.

**Index Terms—** Visible light communication, optical reconfigurable intelligent surface, friendly jamming, physical-layer security, deep reinforcement learning, sample efficiency.

---

## I. Introduction

Visible light communication (VLC) exploits solid-state light-emitting diode (LED) illumination infrastructure to deliver high-rate, license-free indoor wireless access [5]. Because optical intensity signals propagate openly across illuminated rooms, any photodetector within the line-of-sight (LOS) footprint can intercept transmissions intended for a legitimate receiver (Bob), creating an inherent wiretap vulnerability [1], [2], [8]. Physical-layer security (PLS) addresses this channel-level exposure by exploiting spatial propagation differences between Bob and an eavesdropper (Eve), complementing rather than replacing upper-layer cryptographic authentication [2].

Among indoor VLC PLS mechanisms, friendly jamming (FJ) uses auxiliary ceiling luminaires to transmit controlled artificial interference that degrades Eve's signal-to-interference-plus-noise ratio while limiting distortion at Bob [6], [7]. When channel state information is uncertain or time-varying, closed-form beamformer design becomes intractable, motivating model-free reinforcement learning. In particular, Liu et al. [13] introduced a deep reinforcement learning friendly-jamming (DRL-FJ) controller combining a convolutional neural network (CNN) feature extractor with an action-indexed differentiable neural dictionary (DND) [16] to learn discrete jamming policies from observed system utility.

Optical reconfigurable intelligent surfaces (RIS) provide an additional degree of spatial control by redirecting incident light through programmable mirror arrays or metasurfaces [9], [11]. Unlike radio-frequency phase shifters, a specular optical mirror array steers geometric reflection cones across all transmitters and receivers simultaneously using a shared physical facet-normal vector [9]. Consequently, a mirror tilted to reinforce the Alice--Bob link can inadvertently reflect friendly jamming energy toward Bob or Eve, requiring unified evaluation of every source--receiver path under the same installed facet geometry.

Integrating discrete RIS configuration selection into a DRL-FJ agent creates a fundamental learning trade-off [17]. In a four-jammer system with five-level weight quantization, FJ control spans $5^4 = 625$ actions; adding a five-state RIS codebook expands the joint action space five-fold to $3,125$ actions. Although the joint space strictly contains the fixed-alignment policy set, combinatorial expansion can dilute finite-budget exploration and delay convergence to high-utility configurations. Whether extending the training budget resolves this exploration deficit under matched neural architectures remains an open empirical question.

In this work, we conduct a controlled empirical comparison of no-RIS, fixed-alignment RIS, and joint RIS/FJ control within an extended CNN--DND simulator. Rather than claiming algorithmic priority or reproducing the exact numerical curves of [13], we isolate the effect of action-space expansion through four contributions: (i) a physically consistent, conservation-bounded six-facet specular optical RIS model coupled to the DRL-FJ environment; (ii) an architecturally matched protocol enforcing identical CNN dimensions ($m_0=11$, 497,000 parameters) across all schemes over 90 independent runs spanning 2,000, 5,000, and 10,000 training slots; (iii) exhaustive finite-grid enumeration separating achievable discrete optima from learned-policy gaps and quantifying zero-shot transfer degradation across perturbed geometries; and (iv) an independent current-domain 4-PAM mutual-information and bit-error-rate (BER) diagnostic that decouples physical-layer feasibility from inherited baseline reward approximations.

---

## II. Related Work and Research Gap

Information-theoretic PLS for optical intensity channels was formalized from Wyner's wiretap framework [1], [2] and specialized to peak- and average-power-constrained optical channels by Lapidoth et al. [4]. Mostafa and Lampe [6] established MISO beamforming and artificial-noise design for indoor VLC wiretap channels, while Cho et al. [7] demonstrated simultaneous beamforming and spatial jamming to maximize secrecy capacity. Comprehensive surveys by Pathak et al. [5] and Arfaoui et al. [8] document the sensitivity of VLC secrecy to receiver geometry, field-of-view (FoV) limits, and spatial correlation between Bob and Eve.

To overcome static direct-link limitations, optical RIS architectures have been analyzed using Lambertian geometric-optics models [3], [9], [11]. Abdelhady et al. [9] contrasted metasurfaces with specular mirror arrays, showing that mirror orientations govern reflected irradiance footprints. For VLC security specifically, Qian et al. [10] optimized reflected-spot locations via particle swarm optimization and benchmarked against fixed Bob-aligned reflection and no-IRS operation. Learning-based joint controllers have also been explored: Saifaldeen et al. [12] applied continuous-action deep deterministic policy gradients (DDPG) over approximately $100,000$ iterations with mobile users, and Liu et al. [14] investigated inverse pre-reflection model-driven DRL for RIS-assisted secure VLC (as documented in its primary abstract; full text was unavailable for this study).

Despite these advances, existing studies leave a specific methodological gap. Deep Q-learning and episodic-memory controllers [15], [16] face severe sample-efficiency degradation when discrete action spaces grow combinatorially [17]. Prior VLC RIS works typically evaluate either continuous actor-critic policies at large iteration counts [12] or heuristic optimizers [10], without isolating whether a discrete-action CNN--DND agent [13] can reliably exploit joint RIS/FJ control when feature-extractor capacity and training slots are strictly matched against fixed RIS alignment. Furthermore, literal baseline BER expressions [13] do not preserve sign-inversion symmetry under independent uniform jamming, leaving physical QoS feasibility underexplored. This paper addresses both gaps through controlled matched-budget experiments, exhaustive finite-grid reference bounds, and a consistent current-domain diagnostic.

---

## III. System Model and Problem Formulation

### A. Room Geometry and Threat Model
We consider a $5.0 \times 5.0 \times 3.0\text{ m}$ indoor room. Alice is mounted at the ceiling center $(2.5, 2.5, 3.0)\text{ m}$, surrounded by $N_J = 4$ friendly-jammer fixtures at $(1.5, 1.5, 3.0)$, $(1.5, 3.5, 3.0)$, $(3.5, 1.5, 3.0)$, and $(3.5, 3.5, 3.0)\text{ m}$. Each luminaire comprises $N_L = 4$ downward-pointing ($-\hat{\mathbf{z}}$) Lambertian LEDs. Legitimate receiver Bob and passive eavesdropper Eve are positioned at $(1.8, 1.6, 0.85)\text{ m}$ and $(3.2, 3.4, 0.85)\text{ m}$, respectively, both facing vertically upward ($+\hat{\mathbf{z}}$). The planar optical RIS is centered on the south wall at $(2.5, 0.25, 2.6)\text{ m}$ with nominal outward normal $+\hat{\mathbf{y}}$.

Eve is modeled as a passive wiretapper whose coordinates are known to the codebook builder and simulator, consistent with static benchmark evaluation [13]. Human body blockage, receiver mobility, and active jamming attacks are excluded from the primary training protocol and examined separately via zero-shot geometric transfer tests in Section VI.

### B. Direct and Effective Optical Channels
Following the standard Lambertian optical channel model [3], [5], the direct optical path gain $G_{sr}^{\rm dir}$ from fixture $s \in \{A, J_1, \dots, J_4\}$ to receiver $r \in \{B, E\}$ is nonzero only when the incidence angle $\psi_{sr}$ lies within the receiver FoV semi-angle $\Psi_c = 60^\circ$:

$$G_{sr}^{\rm dir}=N_L\frac{(m+1)A_P}{2\pi d_{sr}^2} \cos^m\phi_{sr}\cos\psi_{sr}\,g_c, \quad 0 \le \psi_{sr} \le \Psi_c, \tag{1}$$

where $d_{sr}$ is the Euclidean link distance, $\phi_{sr}$ is the emission angle relative to $-\hat{\mathbf{z}}$, $A_P = 10^{-4}\text{ m}^2$ is the photodetector area, $m = -\ln 2 / \ln(\cos\Phi_{1/2}) = 1.0$ is the Lambertian order for half-power semi-angle $\Phi_{1/2} = 60^\circ$, and $g_c = n_0^2/\sin^2\Psi_c = 3.0$ is the optical concentrator gain for refractive index $n_0 = 1.5$ with unity filter transmission. Applying photodiode responsivity $R_{\rm PD} = 0.54\text{ A/W}$ and electrical-to-optical conversion $\eta = 1.0\text{ W/A}$ once yields the electrical channel gain:

$$h_{sr} = R_{\rm PD}\eta G_{sr}, \qquad h_{sr}(q) = h_{sr}^{\rm dir} + R_{\rm PD}\eta \sum_{k=1}^{6} G_{srk}^{\rm RIS}(q), \tag{2}$$

where $G_{srk}^{\rm RIS}(q)$ denotes the specular optical gain contributed by RIS mirror facet $k \in \{1,\dots,6\}$ under discrete configuration $q \in \mathcal{Q}$. Because indoor intensity-modulated VLC links are mutually incoherent, optical power contributions sum linearly prior to electrical conversion without coherent phase cancellation.

### C. Inherited Secrecy, BER, and Optimization Objective
To preserve strict comparability with the DRL-FJ simulator [13], the primary training and evaluation runs retain its implemented rate and BER expressions. Let $\mathbf{w} = [w_1, w_2, w_3, w_4]^T \in \mathcal{W}^4$ denote the friendly-jamming weight vector, where each element is quantized to five levels $\mathcal{W} = \{-1.0, -0.5, 0.0, 0.5, 1.0\}$ ($|\mathcal{W}^4| = 625$ vectors). Defining $b = \mathbf{h}_{JB}(q)^T\mathbf{w}$, $e_J = |\mathbf{h}_{JE}(q)^T\mathbf{w}|$, and signal drive amplitude $a = \alpha I_D = 0.1\text{ A}$ (for modulation index $\alpha = 0.1$ and bias $I_D = P_T/\eta = 1.0\text{ A}$), Bob's rate term is

$$B(\mathbf{w}, q) = \frac{1}{2}\log_2\!\left(1 + \frac{2h_{AB}(q)^2 a^2}{\pi\mathrm{e}(\sigma_B^2 + 2b^2 a^2)}\right), \tag{3}$$

and Eve's leakage term for $h_{AE}(q) > 0$ and $e_J > 0$ (with $\ell = \log_2\sqrt{\mathrm{e}}$) is

$$L_E(\mathbf{w}, q) = \min\!\left\{\log_2\frac{h_{AE}(q)}{e_J} + \frac{e_J}{h_{AE}(q)}\ell,\;\; \frac{h_{AE}(q)}{e_J}\ell\right\}. \tag{4}$$

The secrecy metric is $R_s(\mathbf{w}, q) = \max(0, B(\mathbf{w}, q) - L_E(\mathbf{w}, q))$ in bps/Hz, returning $B$ if $h_{AE}=0$ and $0$ if $h_{AE}>0, e_J=0$. The inherited Bob error metric is

$$p_B(\mathbf{w}, q) = \frac{3}{4}\operatorname{erfc}\!\left(\sqrt{\frac{2P_T\big(h_{AB}(q)+b\big)^2}{5\sigma_B^2}}\right), \qquad P_T = 1.0, \tag{5}$$

using the numerical baseline noise parameter $\sigma_B^2 = 10^{(-98.79-30)/10} = 1.3213\times 10^{-13}$. To prevent negative weight sums from artificially generating reward, we enforce an explicit nonnegative $\ell_1$ amplitude cost $E(\mathbf{w}) = \sum_{i=1}^{4}|w_i|$. The discrete control optimization problem per slot maximizes expected discounted system utility:

$$\max_{\pi} \;\; \mathbb{E}_{\pi}\!\left[\sum_{t=0}^{\infty} \beta^t U(\mathbf{w}_t, q_t)\right] \quad \text{s.t.} \quad \mathbf{w}_t \in \mathcal{W}^4,\;\; q_t \in \mathcal{Q}_{\text{mode}}, \tag{6}$$

where $\beta = 0.5$ is the discount factor, $\mathcal{Q}_{\text{mode}}$ is $\{0\}$ (no RIS), $\{1\}$ (fixed RIS), or $\{0,1,2,3,4\}$ (joint control), and instantaneous utility is

$$U(\mathbf{w}, q) = R_s(\mathbf{w}, q) - \delta_1 p_B(\mathbf{w}, q) - \delta_2 \sum_{i=1}^{4}|w_i|, \tag{7}$$

with $\delta_1 = 3.5$ and $\delta_2 = 0.4$. Near-zero modeled BER from floating-point underflow in (5) is treated as numerical underflow rather than measured hardware reliability.

---

## IV. Finite-Aperture Optical RIS Model

Within a $1.0 \times 0.5\text{ m}$ wall envelope, six square mirror facets are arranged in a $2 \times 3$ grid with horizontal pitch $1/3\text{ m}$ and vertical pitch $0.25\text{ m}$. Each facet has side length $0.9\min(1/3, 0.25)/\sqrt{2} = 0.15910\text{ m}$ for collision-free rotation up to $85^\circ$ from $+\hat{\mathbf{y}}$, yielding a total active mirror area of $0.151875\text{ m}^2$ and specular reflectivity $\rho = 0.85$.

For source position $\mathbf{S}$, facet center $\mathbf{M}_k$, and unit normal $\mathbf{n}_k$, the virtual image source is

$$\mathbf{S}'_k = \mathbf{S} - 2\big[(\mathbf{S} - \mathbf{M}_k)\cdot\mathbf{n}_k\big]\mathbf{n}_k, \tag{8}$$

with the LED axis reflected identically. Rays from $\mathbf{S}'_k$ through the four facet corners project onto the receiver plane ($z = 0.85\text{ m}$) and are clipped against a square entrance pupil of area $A_P g_c$ via Sutherland--Hodgman clipping to form polygon $\mathcal{C}_{srk}$. Integrating Lambertian irradiance over $\mathcal{C}_{srk}$ via symmetric three-point triangle quadrature gives

$$J_{srk} = \int_{\mathcal{C}_{srk}} \frac{m+1}{2\pi L^2} \cos^m\phi' \cos\psi'\,\mathbf{1}_{\rm FOV}\,dA, \tag{9}$$

while the fraction of emitted LED power intercepted by mirror square $\mathcal{T}_k$ is computed via $3 \times 3$ Gauss--Legendre quadrature:

$$F_{sk} = \int_{\mathcal{T}_k} \frac{m+1}{2\pi d^2} \cos^m\phi\,[\cos\theta]_+\,dA. \tag{10}$$

To enforce physical energy conservation per link, the implemented optical RIS path gain is

$$G_{srk}^{\rm RIS} = \rho N_L \min(J_{srk}, F_{sk}). \tag{11}$$

The RIS operates over a five-state discrete codebook $\mathcal{Q} = \{0,1,2,3,4\}$: $q=0$ is stowed/inactive ($G_{srk}^{\rm RIS} \equiv 0$); $q=1$ aims all six facets from Alice toward Bob; $q=2$ assigns facets round-robin across the four jammers toward Eve; $q=3$ splits facets $1$--$3$ (Alice$\to$Bob) and $4$--$6$ (Jammers$\to$Eve); and $q=4$ holds all normals along $+\hat{\mathbf{y}}$. Every link is evaluated under the single installed set of six normals $\mathbf{n}_k(q)$.

---

## V. Matched DRL Controller and Experimental Protocol

All three schemes share an identical CNN--DND architecture adapted from [13]. At slot $t$, the agent observes

$$\mathbf{s}_t = \big[p_{B,t-1},\; R_{s,t-1},\; h_{AB}(q_{t-1}),\; E_{t-1}\big]^T. \tag{12}$$

A sliding window of $M = 11$ prior state--action pairs plus $\mathbf{s}_t$ forms history $\boldsymbol{\phi}_t$ (92 entries for no-RIS/fixed; 103 entries for joint control with $\tilde{q}_t = q_t/2 - 1 \in [-1,1]$). Protocol v2 sets $m_0 = 11$ across all schemes, zero-padding both histories into a uniform $11 \times 11$ tensor. The CNN applies 20 filters ($3\times 3$) and 40 filters ($2\times 2$), flattening to $2,560$ units before dense layers $2560 \to 180 \to 180$ produce key $\mathbf{k}_t \in \mathbb{R}^{180}$ ($497,000$ parameters across all schemes). Action-indexed DND tables $\mathcal{D}_a$ [16] use Gaussian weights $\exp(-\|\mathbf{k}_t - \mathbf{k}_j\|_2^2/2)$, Q-learning step size $\lambda=0.5$, discount $\beta=0.5$, SGD learning rate $0.01$, minibatch size $4$, and $\epsilon_t = \max(0.02, 0.15 \cdot 0.998^{t-11})$.

Because greedy selection queries $|\mathcal{A}|$ dictionaries, per-slot lookup complexity scales as $O(|\mathcal{A}| \cdot \bar{M}_D \cdot d_k)$ ($d_k=180$), giving joint control a five-fold action-enumeration factor over fixed RIS. We executed 90 fresh-start runs (3 schemes $\times$ 10 seeds $\{42,\dots,51\}$ $\times$ 3 budgets $\{2000, 5000, 10000\}$), followed by 1,000 frozen greedy evaluation slots ($\epsilon=0$). Seeds ($n=10$, $df=9$) are the independent statistical replicates, with joint-minus-fixed utility at 10,000 slots designated as the primary contrast and post-hoc Holm adjustments applied across all 18 contrasts.

---

## VI. Results, Supplementary Checks, and Discussion

### A. Matched Budget Comparison

| Slots | Scheme | Utility ($U$) | Secrecy (bps/Hz) | Coverage (\%) | Time (s) |
|---:|:---|---:|---:|---:|---:|
| 2,000 | No RIS | $0.5005 \pm 0.0383$ | $1.3205 \pm 0.0405$ | 28.59 | 37.2 |
| 2,000 | Fixed RIS | $0.6178 \pm 0.0888$ | $1.4978 \pm 0.0793$ | 23.58 | 41.3 |
| 2,000 | Joint RIS/FJ | $0.6565 \pm 0.0813$ | $1.4565 \pm 0.0604$ | 4.26 | 47.4 |
| 5,000 | No RIS | $0.5005 \pm 0.0383$ | $1.3205 \pm 0.0405$ | 34.94 | 209.2 |
| 5,000 | Fixed RIS | $0.6396 \pm 0.0797$ | $1.4996 \pm 0.0786$ | 30.43 | 207.8 |
| 5,000 | Joint RIS/FJ | $0.6565 \pm 0.0813$ | $1.4565 \pm 0.0604$ | 6.12 | 280.4 |
| 10,000 | No RIS | $0.5005 \pm 0.0383$ | $1.3205 \pm 0.0405$ | 45.36 | 1781.7 |
| 10,000 | Fixed RIS | $0.7056 \pm 0.0632$ | $1.5656 \pm 0.0766$ | 41.30 | 1608.2 |
| 10,000 | Joint RIS/FJ | $0.7239 \pm 0.0784$ | $1.4839 \pm 0.0598$ | 9.11 | 1632.2 |

At 10,000 slots, the primary paired utility difference (joint minus fixed) is $+0.0183$ (95\% CI $[-0.1677, +0.2043]$, $p = 0.82887$), and the secrecy difference is $-0.0817\text{ bps/Hz}$ (95\% CI $[-0.2996, +0.1362]$, $p = 0.41825$). Joint control reduces mean amplitude cost ($1.90$ vs. $2.15$ for fixed RIS), trading secrecy for lower $\ell_1$ penalty. Compared with no RIS, fixed RIS improves utility by $+0.2051$ (unadjusted $p = 0.00034$, Holm-$t$ $p = 0.00614$, Holm sign-flip $p = 0.07031$) and secrecy by $+0.2451\text{ bps/Hz}$ (unadjusted $p = 0.00409$, Holm-$t$ $p = 0.06956$).

Exhaustive enumeration across all 3,125 nominal actions confirms that $q=1$ achieves both the global finite-grid maximum utility ($U^* = 0.995914$) and secrecy ($R_s^* = 1.841295\text{ bps/Hz}$). Even at 10,000 slots, joint control visits only 9.11\% (284.8 actions) of its action set, and 4 of 10 seeds terminate in sub-optimal configurations ($q=2, 3,$ or $4$).

### B. Zero-Shot Geometry Transfer and 4-PAM Diagnostic
When the 30 nominal-trained 10,000-slot policies are evaluated zero-shot for 200 slots across four altered geometries (with updated RIS codebooks), performance collapses without retraining: changed positions yield negative mean utilities ($-0.6451$ to $-0.5608$, oracle gaps $>1.6$), swapped Bob/Eve positions yield zero secrecy, and colocated receivers confirm zero oracle utility as a negative control.

To verify physical consistency independent of (5), we evaluate a current-domain Gray-labelled 4-PAM channel with uniform independent jamming $J \sim \mathcal{U}[-A, A]$ and noise variance $\sigma_r^2 = V_{\rm ref}10^{-s/10}$ ($s \in \{10, 20, 30\}\text{ dB}$):

$$p_r(y \mid x) = \frac{1}{2b_r\sigma_r}\int_{-b_r}^{b_r}\varphi\!\left(\frac{y - h_{Ar}x - u}{\sigma_r}\right)du, \quad R_{\mathrm{diag}} = [I_B - I_E]_+, \tag{13}$$

and midpoint-decision BER $P_{b,B} = \frac{1}{8}\sum_{m,n=0}^{3} d_H(\boldsymbol{\beta}_m, \boldsymbol{\beta}_n)\int_{\tau_n}^{\tau_{n+1}} p_B(y\mid x_m)\,dy$. Under $P_{b,B} \le 10^{-3}$, 10 dB SNR is infeasible across all geometries, whereas 20 dB and 30 dB achieve QoS-feasible positive secrecy ($1.6586$--$1.6673$ bits/use nominally; $1.7009$--$1.7315$ bits/use in changed positions) and $0.0000$ bits/use under colocation.

---

## VII. Limitations and Conclusion

This study is bounded by a stationary nominal training geometry, known Eve coordinates, neglected RIS switching power/diffraction, and inherited baseline rate/BER conventions. All 90 saved policies were freshly reloaded and replayed over 1,000 slots each ($360,000$ metric values), matching stored records within $10^{-10}$ absolute tolerance. Within the tested budgets, joint discrete RIS/FJ control offers no statistically established gain over fixed Bob-aligned reflection, indicating that decoupling static or slowly updated RIS alignment from fast jammer optimization provides a more sample-efficient architecture for stationary indoor VLC links.

---

## References

1. A. D. Wyner, "The wire-tap channel," *Bell Syst. Tech. J.*, vol. 54, no. 8, pp. 1355–1387, 1975.
2. M. Bloch, J. Barros, M. R. D. Rodrigues, and S. W. McLaughlin, "Wireless information-theoretic security," *IEEE Trans. Inf. Theory*, vol. 54, no. 6, pp. 2515–2534, 2008.
3. J. M. Kahn and J. R. Barry, "Wireless infrared communications," *Proc. IEEE*, vol. 85, no. 2, pp. 265–298, 1997.
4. A. Lapidoth, S. M. Moser, and M. A. Wigger, "On the capacity of free-space optical intensity channels," *IEEE Trans. Inf. Theory*, vol. 55, no. 10, pp. 4449–4461, 2009.
5. P. H. Pathak, X. Feng, P. Hu, and P. Mohapatra, "Visible light communication, networking, and sensing: A survey, potential and challenges," *IEEE Commun. Surveys Tuts.*, vol. 17, no. 4, pp. 2047–2077, 2015.
6. A. Mostafa and L. Lampe, "Physical-layer security for MISO visible light communication channels," *IEEE J. Sel. Areas Commun.*, vol. 33, no. 9, pp. 1806–1818, 2015.
7. S. Cho, G. Chen, and J. P. Coon, "Enhancement of physical layer security with simultaneous beamforming and jamming for visible light communication systems," *IEEE Trans. Inf. Forensics Security*, vol. 14, no. 10, pp. 2633–2648, 2019.
8. M. A. Arfaoui et al., "Physical layer security for visible light communication systems: A survey," *IEEE Commun. Surveys Tuts.*, vol. 22, no. 3, pp. 1887–1908, 2020.
9. A. M. Abdelhady, A. K. Sultan-Salem, O. Amin, B. Shihada, and M.-S. Alouini, "Visible light communications via intelligent reflecting surfaces: Metasurfaces vs mirror arrays," *IEEE Open J. Commun. Soc.*, vol. 2, pp. 1–20, 2021.
10. L. Qian, X. Chi, L. Zhao, and A. Chaaban, "Secure visible light communications via intelligent reflecting surfaces," in *Proc. IEEE ICC*, 2021, pp. 1–6.
11. S. Aboagye, A. R. Ndjiongue, T. M. N. Ngatched, O. A. Dobre, and H. V. Poor, "RIS-assisted visible light communication systems: A tutorial," *IEEE Commun. Surveys Tuts.*, vol. 25, no. 1, pp. 251–288, 2023.
12. D. A. Saifaldeen, B. S. Ciftler, M. M. Abdallah, and K. A. Qaraqe, "DRL-based IRS-assisted secure visible light communications," *IEEE Photon. J.*, vol. 14, no. 6, pp. 1–9, 2022.
13. S. Liu, X. Liu, X. Du, and M. Guizani, "Smart jamming for secrecy: Deep reinforcement learning enabled secure visible light communication," *IEEE Trans. Wireless Commun.*, vol. 23, no. 12, pp. 17915–17928, 2024.
14. S. Liu, H. Zhang, L. Song, and Z. Han, "Optical reflecting intelligent surface-assisted secure visible light communication: An inverse pre-reflection model-driven deep reinforcement learning approach," *IEEE Trans. Wireless Commun.*, vol. 25, pp. 19162–19178, 2026.
15. V. Mnih et al., "Human-level control through deep reinforcement learning," *Nature*, vol. 518, no. 7540, pp. 529–533, 2015.
16. A. Pritzel et al., "Neural episodic control," in *Proc. ICML*, vol. 70, 2017, pp. 2827–2836.
17. G. Dulac-Arnold et al., "Deep reinforcement learning in large discrete action spaces," *arXiv preprint arXiv:1512.07679*, 2015.
