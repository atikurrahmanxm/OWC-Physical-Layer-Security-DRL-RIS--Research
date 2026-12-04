#!/usr/bin/env python3
"""
Builds equation.pdf: A comprehensive, color-coded visual & mathematical guide
to every equation in manuscript/research_draft_v2/main.tex, highlighting newly
added Optical RIS, L1-cost, DRL-parity, and 4-PAM diagnostic equations vs. the
inherited 2024 baseline, complete with symbol tables and worked numerical checks.
"""

import io
import os
import subprocess
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


ROOT = Path(__file__).resolve().parent.parent


def render_math_svg(latex_expr: str, fontsize: int = 13) -> str:
    fig = plt.figure(figsize=(8.5, 0.9))
    fig.patch.set_alpha(0.0)
    fig.text(0.5, 0.5, f"${latex_expr}$", ha="center", va="center", fontsize=fontsize, color="#0f172a")
    buf = io.StringIO()
    fig.savefig(buf, format="svg", bbox_inches="tight", pad_inches=0.06, transparent=True)
    plt.close(fig)
    svg = buf.getvalue()
    # Strip XML declaration for clean inline HTML embedding
    idx = svg.find("<svg")
    return svg[idx:] if idx != -1 else svg


EQUATIONS = [
    # --- SECTION A: BASELINE (INHERITED) ---
    {
        "num": "Eq. (1)",
        "tag": "BASELINE (Liu et al. 2024)",
        "tag_class": "badge-base",
        "card_class": "card-base",
        "title": "Direct Line-of-Sight (LOS) Optical Path Gain",
        "latex": r"G_{sr}^{\mathrm{dir}} = N_L \frac{(m+1)A_P}{2\pi d_{sr}^2} \cos^m(\phi_{sr}) \cos(\psi_{sr})\, g_c \quad (0 \leq \psi_{sr} \leq \Psi_c)",
        "code_ref": "vlc/channel.py -> compute_los_gain()",
        "how": "Calculates how much optical power reaches receiver r (Bob or Eve) directly from fixture s (Alice or a Jammer). It spreads over a sphere (2πd²) and scales by the LED Lambertian beam pattern cos^m(φ), receiver angle cos(ψ), detector area A_P=10⁻⁴ m², N_L=4 LEDs, and concentrator gain g_c = n₀²/sin²(Ψ_c) = 3.0. If the receiver angle exceeds the 60° Field of View (Ψ_c), gain is 0.",
        "bn": "সিলিং-এর LED (Alice বা জ্যামার) থেকে সরাসরি লাইট কতটুকু Bob বা Eve-এর রিসিভারে পৌঁছায় তা বের করে। দূরত্ব d বাড়লে আলো কমে, আর রিসিভারের ৬০° Field of View (FoV)-এর বাইরে গেলে গেইন শূন্য হয়ে যায়।",
        "symbols": "N_L=4 LEDs; m = -ln(2)/ln(cos 60°)=1.0; A_P=10⁻⁴ m²; d_sr=Euclidean distance (m); φ_sr=emission angle; ψ_sr=incidence angle; g_c=3.0."
    },
    {
        "num": "Eq. (2)",
        "tag": "BASELINE (Liu et al. 2024)",
        "tag_class": "badge-base",
        "card_class": "card-base",
        "title": "Optical-to-Electrical Channel Conversion",
        "latex": r"h_{sr} = R_{\mathrm{PD}} \eta G_{sr}, \qquad R_{\mathrm{PD}} = 0.54\ \mathrm{A/W},\ \eta = 1.0\ \mathrm{W/A}",
        "code_ref": "vlc/channel.py -> get_all_channel_gains()",
        "how": "Converts dimensionless optical path gain G_sr into electrical channel gain h_sr (in A/W) using photodetector responsivity R_PD and LED electrical-to-optical efficiency η. Applied strictly once so responsivity is never double-counted.",
        "bn": "অপটিক্যাল পাথ গেইন G_sr-কে ফটোডায়োডের রেসপন্সিভিটি R_PD = 0.54 দিয়ে গুণ করে ইলেকট্রিক্যাল কারেন্ট গেইনে (h_sr) রূপান্তর করে।",
        "symbols": "R_PD = 0.54 A/W (photodiode responsivity); η = 1.0 W/A (electro-optical conversion efficiency)."
    },
    # --- NEW: EFFECTIVE CHANNEL ---
    {
        "num": "Eq. (3)",
        "tag": "NEWLY ADDED — Optical RIS",
        "tag_class": "badge-new",
        "card_class": "card-new",
        "title": "Total Effective Channel Gain with 6-Facet Optical RIS",
        "latex": r"h_{sr}(q) = h_{sr}^{\mathrm{dir}} + R_{\mathrm{PD}}\eta \sum_{k=1}^{6} G_{srk}^{\mathrm{RIS}}(q)",
        "code_ref": "vlc/ris_environment.py -> _update_channel()",
        "how": "Adds the reflected optical power from all K=6 RIS mirror facets (under codebook state q ∈ {0,1,2,3,4}) to the direct LOS channel before electrical conversion. Because indoor VLC is incoherent intensity modulation, optical powers add linearly (no phase cancellation).",
        "bn": "এটি আমাদের নতুন যোগ করা সমীকরণ: সরাসরি লাইটের সাথে ৬টি RIS আয়না থেকে প্রতিফলিত হওয়া আলো যোগ করে মোট কার্যকর চ্যানেল গেইন h_sr(q) বের করে। যেহেতু VLC ইনকোহেরেন্ট আলো, তাই পাওয়ার সরাসরি যোগ হয়।",
        "symbols": "q ∈ {0,1,2,3,4} RIS codebook index; k=1..6 mirror facets; G_srk^RIS(q) = specular mirror gain of facet k."
    },
    # --- BASELINE: CAPACITY, SECRECY, BER ---
    {
        "num": "Eq. (4)",
        "tag": "BASELINE (Liu et al. 2024)",
        "tag_class": "badge-base",
        "card_class": "card-base",
        "title": "Bob's Achievable Rate Term (B)",
        "latex": r"B = \frac{1}{2}\log_2\!\left(1 + \frac{2 h_{AB}(q)^2 a^2}{\pi e (\sigma_B^2 + 2 b^2 a^2)}\right), \qquad b = \mathbf{h}_{JB}^{T}\mathbf{w},\ \ a = \alpha I_D = 0.1",
        "code_ref": "vlc/secrecy.py -> compute_secrecy_rate()",
        "how": "Computes Bob's optical channel rate lower bound (from 2024 paper). Notice how RIS configuration q boosts the numerator h_AB(q)² directly, while any residual jamming leakage b = h_JB^T w onto Bob appears in the denominator as interference.",
        "bn": "Bob কত দ্রুত নিরাপদ ডেটা পাচ্ছে (bps/Hz) তার মান বের করে। RIS চালু থাকলে h_AB(q) বেড়ে যায়, আর জ্যামারের সিগন্যাল Bob-এর কাছে বেশি পৌঁছালে (b বড় হলে) রেট কমে যায়।",
        "symbols": "a = α·I_D = 0.1×1.0 = 0.1 A (signal amplitude); b = h_JB^T w (jammer signal at Bob); σ_B² = 1.3213×10⁻¹³ (-98.79 dBm)."
    },
    {
        "num": "Eq. (5)",
        "tag": "BASELINE (Liu et al. 2024)",
        "tag_class": "badge-base",
        "card_class": "card-base",
        "title": "Eve's Leakage Term (L_E) & Secrecy Rate (R_s)",
        "latex": r"L_E = \min\!\left\{\log_2\frac{h_{AE}}{e_J} + \frac{e_J}{h_{AE}}\ell,\ \ \frac{h_{AE}}{e_J}\ell\right\}, \qquad R_s = \max(0,\ B - L_E)",
        "code_ref": "vlc/secrecy.py -> compute_secrecy_rate()",
        "how": "Measures Eve's wiretap information leakage L_E using the ratio of Alice-to-Eve signal h_AE over jammer-to-Eve interference e_J = |h_JE^T w|, where ℓ = log₂(√e) ≈ 0.7213. When e_J increases, L_E shrinks, increasing secrecy rate R_s = max(0, B - L_E). Boundary rule from 2024 code: if h_AE > 0 and e_J = 0, R_s = 0.",
        "bn": "Eve কতটুকু তথ্য চুরি করতে পারছে (L_E) তা বের করে। Eve-এর ওপর জ্যামারের আওয়াজ e_J বাড়লে L_E কমে এবং Secrecy Rate (R_s = B - L_E) বেড়ে যায়। জ্যামিং শূন্য হলে (e_J=0) সিক্রেসি ০ ধরা হয়।",
        "symbols": "e_J = |h_JE^T w| (jammer magnitude at Eve); ℓ = log₂(√e); R_s reported in bps/Hz."
    },
    {
        "num": "Eq. (6)",
        "tag": "BASELINE (Liu et al. 2024)",
        "tag_class": "badge-base",
        "card_class": "card-base",
        "title": "Inherited Bob 4-PAM Bit Error Rate (p_B)",
        "latex": r"p_B = \frac{3}{4}\mathrm{erfc}\!\left(\sqrt{\frac{2 P_T (h_{AB} + b)^2}{5 \sigma_B^2}}\right), \qquad P_T = 1.0",
        "code_ref": "vlc/secrecy.py -> compute_bob_ber()",
        "how": "Evaluates Bob's error rate using the literal 2024 baseline expression. Note: at high optical SNR in IEEE-754 64-bit floating-point, erfc(large) underflows to 0.0 (numerical underflow, not a claim of zero hardware bit errors). Also note the signed (h_AB + b)² convention is inherited literally—which motivated our separate Eq. (13)-(15) diagnostic.",
        "bn": "Bob-এর সিগন্যালে কত শতাংশ ভুল হচ্ছে (BER) তা মাপে। SNR অনেক বেশি হলে কম্পিউটারে erfc-এর মান 0.0 দেখায় (এটি ফ্লোটিং-পয়েন্ট আন্ডারফ্লো, হার্ডওয়্যার জিরো এরর নয়)।",
        "symbols": "P_T = 1.0 W; h_AB = effective Alice-Bob gain; b = h_JB^T w; σ_B² = 1.3213×10⁻¹³."
    },
    {
        "num": "Eq. (7)",
        "tag": "MODIFIED — Explicit L1 Energy Cost",
        "tag_class": "badge-mod",
        "card_class": "card-mod",
        "title": "DRL System Utility (Reward) with Nonnegative L1 Cost",
        "latex": r"U = R_s - 3.5\,p_B - 0.4\,E, \qquad E = \sum_{i=1}^{4} |w_i|",
        "code_ref": "vlc/secrecy.py -> compute_system_utility(energy_model='l1')",
        "how": "This is the exact reward the DRL agent maximizes. Unlike the ambiguous literal signed sum in the 2024 paper (where negative weights w_i < 0 could artificially create 'negative energy' reward), we enforce physically valid nonnegative L1 amplitude cost E = Σ|w_i| ∈ [0, 4.0].",
        "bn": "এটিই DRL এজেন্টের মূল রিওয়ার্ড ফাংশন। আমরা এখানে মডিফাই করে স্পষ্ট L1 এনার্জি খরচ (Σ|w_i|) ব্যবহার করেছি, যাতে নেগেটিভ ওয়েট দিলে এনার্জি খরচ মাইনাস হয়ে অযথা রিওয়ার্ড না বাড়ে।",
        "symbols": "δ₁ = 3.5 (BER penalty); δ₂ = 0.4 (jammer cost weight); w_i ∈ {-1, -0.5, 0, 0.5, 1}."
    },
    # --- SECTION B: NEWLY ADDED OPTICAL RIS MODEL ---
    {
        "num": "Eq. (8)",
        "tag": "NEWLY ADDED — Optical RIS Geometry",
        "tag_class": "badge-new",
        "card_class": "card-new",
        "title": "Mirror Image Source Reflection & Facet Geometry",
        "latex": r"\mathbf{S}'_k = \mathbf{S} - 2\left[(\mathbf{S} - \mathbf{M}_k)\cdot \mathbf{n}_k\right]\mathbf{n}_k",
        "code_ref": "vlc/ris.py -> _reflect_point_across_plane()",
        "how": "Computes the virtual image position S'_k of a ceiling LED S reflected across mirror facet k (center M_k, unit normal n_k). The 2×3 RIS panel sits on the south wall at (2.5, 0.25, 2.6) m with 6 square mirrors of side 0.9·min(1/3, 0.25)/√2 = 0.15910 m (total mirror area 0.151875 m²), reflectivity ρ=0.85, and max tilt 85°.",
        "bn": "আয়নার পেছনে LED-এর প্রতিবিম্ব (Virtual Image S'_k) কোথায় তৈরি হচ্ছে তা বের করে। ২×৩ গ্রিডের ৬টি ছোট আয়না (প্রতিটি 0.1591 m × 0.1591 m) দেয়ালে (2.5, 0.25, 2.6) m পজিশনে বসানো আছে।",
        "symbols": "S = source 3D position; M_k = facet center; n_k = facet unit normal (shared across all transmitters/receivers for state q)."
    },
    {
        "num": "Eq. (9)",
        "tag": "NEWLY ADDED — Optical RIS Physics",
        "tag_class": "badge-new",
        "card_class": "card-new",
        "title": "Clipped Receiver Entrance-Aperture Irradiance Integral",
        "latex": r"J_{srk} = \int_{\mathcal{C}_{srk}} \frac{m+1}{2\pi L^2} \cos^m(\phi') \cos(\psi')\, \mathbf{1}_{\mathrm{FOV}}\, dA",
        "code_ref": "vlc/ris.py -> _integrate_clipped_polygon() (3-pt triangle rule)",
        "how": "Projects rays from virtual image S'_k through the 4 corners of mirror k onto the receiver plane, then clips that footprint polygon against the receiver's effective entrance pupil (area A_P·g_c) using Sutherland-Hodgman clipping to form polygon C_srk. Integrates Lambertian irradiance over C_srk using symmetric 3-point triangle quadrature.",
        "bn": "আয়না থেকে প্রতিফলিত রশ্মি রিসিভারের ওপর যতটুকু জায়গায় পড়ে, সেই অংশকে Sutherland-Hodgman ক্লিপিং দিয়ে কেটে C_srk পলিগনের ওপর আলোর মোট তীব্রতা ইন্টিগ্রেট করে।",
        "symbols": "C_srk = clipped polygon on receiver plane; L = distance from virtual image S'_k to integration point; φ', ψ' = reflected emission/incidence angles."
    },
    {
        "num": "Eq. (10)",
        "tag": "NEWLY ADDED — Optical RIS Physics",
        "tag_class": "badge-new",
        "card_class": "card-new",
        "title": "Mirror Facet Intercepted Power Fraction",
        "latex": r"F_{sk} = \int_{\mathcal{T}_k} \frac{m+1}{2\pi d^2} \cos^m(\phi)\, [\cos\theta]_+\, dA",
        "code_ref": "vlc/ris.py -> _compute_intercepted_fraction() (3×3 Gauss-Legendre)",
        "how": "Computes the total fraction of optical power emitted by LED s that physically hits mirror square T_k, using 3×3 Gauss-Legendre numerical quadrature. This prevents unphysical energy creation when the receiver is very close to the mirror.",
        "bn": "LED থেকে নির্গত আলোর কত অংশ আসলেই k-তম আয়নার (T_k) গায়ে এসে পড়েছে তা 3×3 Gauss-Legendre কোয়াড্রেচার দিয়ে হিসাব করে।",
        "symbols": "T_k = physical mirror square k (0.1591×0.1591 m); d = distance from LED s to facet point; θ = incidence angle on mirror."
    },
    {
        "num": "Eq. (11)",
        "tag": "NEWLY ADDED — Optical RIS Physics",
        "tag_class": "badge-new",
        "card_class": "card-new",
        "title": "Energy-Conserving Specular RIS Path Gain",
        "latex": r"G_{srk}^{\mathrm{RIS}} = \rho\, N_L\, \min(J_{srk},\ F_{sk})",
        "code_ref": "vlc/ris.py -> compute_facet_gain()",
        "how": "Enforces optical power conservation: a mirror facet cannot reflect more power into a receiver than it actually intercepted from the LED (min(J_srk, F_sk)), scaled by mirror reflectivity ρ=0.85 and N_L=4 LEDs per fixture. Evaluated identically across all 5 discrete codebook states q∈{0,1,2,3,4}.",
        "bn": "শক্তি সংরক্ষণ সূত্র নিশ্চিত করে: কোনো আয়না তার গায়ে পড়া আলোর (F_sk) চেয়ে বেশি আলো রিসিভারে পাঠাতে পারবে না—তাই min(J_srk, F_sk) নিয়ে ρ=0.85 দিয়ে গুণ করা হয়েছে।",
        "symbols": "ρ = 0.85 (mirror reflectivity); N_L = 4 LEDs/fixture; q=0(Off), 1(Alice→Bob), 2(Jammers→Eve), 3(Split), 4(Neutral +y)."
    },
    {
        "num": "Eq. (12)",
        "tag": "NEWLY ADDED — Matched DRL Controller",
        "tag_class": "badge-new",
        "card_class": "card-new",
        "title": "DRL State Observation, Joint Action & Matched CNN Input",
        "latex": r"\mathbf{s}_t = \left[p_{B,t-1},\ R_{s,t-1},\ h_{AB}(q_{t-1}),\ E_{t-1}\right]^T, \qquad \tilde{q} = \frac{q}{2} - 1 \in [-1, 1]",
        "code_ref": "vlc/ris_environment.py & vlc/drl_fj.py",
        "how": "At slot t, the agent observes previous BER, secrecy, installed Alice-Bob gain h_AB(q_{t-1}), and cost. Joint actions append normalized RIS index q/2 - 1 (3,125 total actions vs 625 for No-RIS/Fixed). Critically, Protocol v2 pads BOTH 92-entry (Fixed/No-RIS) and 103-entry (Joint) 11-slot histories into an identical 11×11 CNN input (m₀=11, 2,560 dense features, 497,000 params) so comparison is fair.",
        "bn": "প্রতিটি স্লটে এজেন্ট আগের BER, Secrecy, কার্যকর গেইন h_AB ও খরচ দেখে সিদ্ধান্ত নেয়। তুলনা নিরপেক্ষ রাখতে Baseline, Fixed এবং Joint—তিনটি স্কিমেই সমান 11×11 সাইজের CNN ইনপুট (৪,৯৭,০০০ প্যারামিটার) ব্যবহার করা হয়েছে।",
        "symbols": "M=11 sliding window; m₀=11 (121 entries); CNN: 20×(3×3) -> 40×(2×2) -> FC(2560→180→180); DND kernel exp(-||k-k_j||²/2)."
    },
    # --- SECTION C: NEWLY ADDED CURRENT-DOMAIN 4-PAM DIAGNOSTIC ---
    {
        "num": "Eq. (13)",
        "tag": "NEWLY ADDED — 4-PAM Physical Diagnostic",
        "tag_class": "badge-diag",
        "card_class": "card-diag",
        "title": "Consistent Current-Domain 4-PAM Conditional Density",
        "latex": r"p_r(y \mid x) = \frac{1}{2 b_r \sigma_r} \int_{-b_r}^{b_r} \varphi\!\left(\frac{y - h_{Ar} x - u}{\sigma_r}\right) du, \qquad b_r = A|\mathbf{h}_{Jr}^{T}\mathbf{w}|",
        "code_ref": "vlc/channel.py / vlc/secrecy.py (physical diagnostic mode)",
        "how": "Because inherited Eq. (6) lacks sign-flip symmetry in w, we added an independent, physically consistent current-domain check using Gray-labelled 4-PAM symbols X ∈ A{-1,-1/3,1/3,1} and independent uniform jammer J ~ U[-A, A]. Convolving Gaussian noise φ with uniform jamming gives the exact conditional PDF p_r(y|x).",
        "bn": "মূল পেপারের Eq. (6)-এর সীমাবদ্ধতা যাচাই করতে আমরা আলাদা কারেন্ট-ডোমেইন 4-PAM ডায়াগনস্টিক যোগ করেছি। এখানে স্বাধীন জ্যামার ও গাউসিয়ান নয়েজের আসল প্রোবাবিলিটি ডেনসিটি p_r(y|x) বের করা হয়েছে।",
        "symbols": "A = α·I_D = 0.1; b_r = jammer half-width at receiver r; φ = standard normal PDF; σ_r² = V_ref·10^(-SNR/10)."
    },
    {
        "num": "Eq. (14)",
        "tag": "NEWLY ADDED — 4-PAM Physical Diagnostic",
        "tag_class": "badge-diag",
        "card_class": "card-diag",
        "title": "Exact Finite-Alphabet Mutual Information Secrecy (R_diag)",
        "latex": r"I_r = \frac{1}{4}\sum_{m=0}^{3} \int p_r(y \mid x_m)\log_2\frac{p_r(y \mid x_m)}{p_r(y)}\,dy, \qquad R_{\mathrm{diag}} = [I_B - I_E]_+",
        "code_ref": "vlc/secrecy.py (diagnostic mutual information)",
        "how": "Computes exact discrete-input mutual information I_B (for Bob) and I_E (for Eve) in bits per real channel use (capped at log₂4 = 2 bits/use). Unlike Eq. (4)-(5), this never relies on Gaussian-input approximations or ad-hoc no-jamming boundaries.",
        "bn": "আগের আনুমানিক সূত্রের বদলে সরাসরি 4-PAM সিগন্যালের মিউচুয়াল ইনফরমেশন থেকে সিক্রেসি রেট R_diag = [I_B - I_E]_+ বের করে (সর্বোচ্চ ২ বিট/চ্যানেল-ইউজ)।",
        "symbols": "x_m = 4-PAM constellation points; p_r(y) = 0.25 Σ p_r(y|x_m); R_diag ∈ [0, 2] bits/channel use."
    },
    {
        "num": "Eq. (15)",
        "tag": "NEWLY ADDED — 4-PAM Physical Diagnostic",
        "tag_class": "badge-diag",
        "card_class": "card-diag",
        "title": "Uncoded Midpoint-Decision 4-PAM BER (P_{b,B})",
        "latex": r"P_{b,B} = \frac{1}{8}\sum_{m,n=0}^{3} d_H(\beta_m, \beta_n) \int_{\tau_n}^{\tau_{n+1}} p_B(y \mid x_m)\,dy",
        "code_ref": "vlc/secrecy.py (diagnostic midpoint BER)",
        "how": "Evaluates Bob's exact uncoded bit error probability using midpoint thresholds τ = (-∞, -2h_AB·A/3, 0, +2h_AB·A/3, +∞) and Gray-code Hamming distances d_H(β_m, β_n). Used in Table IV to verify QoS feasibility (P_{b,B} ≤ 10⁻³) at 10, 20, and 30 dB reference SNR.",
        "bn": "Bob-এর আসল 4-PAM বিট এরর রেট P_{b,B} বের করে, যা দিয়ে ১০, ২০ ও ৩০ dB SNR-এ QoS শর্ত (P_{b,B} ≤ 10⁻³) পূরণ হচ্ছে কি না তা পরীক্ষা করা হয়েছে।",
        "symbols": "β_m = 2-bit Gray label; d_H = Hamming distance; τ_n = decision thresholds; V_ref = (5/9)(h_AB,ref^dir · A)²."
    }
]


HTML_TEMPLATE = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<title>Paper Equations Explained &amp; Verification Guide</title>
<style>
  @page { size: A4; margin: 14mm 14mm 14mm 14mm; }
  * { box-sizing: border-box; }
  body {
    font-family: "Segoe UI", "Nirmala UI", "Vrinda", -apple-system, BlinkMacSystemFont, Roboto, Arial, sans-serif;
    color: #1e293b;
    line-height: 1.48;
    font-size: 10.2pt;
    margin: 0;
    padding: 0;
  }
  .header {
    border-bottom: 3px solid #1e3a8a;
    padding-bottom: 10px;
    margin-bottom: 14px;
  }
  .header h1 {
    margin: 0 0 4px 0;
    font-size: 16.5pt;
    color: #0f172a;
  }
  .header p {
    margin: 0;
    color: #475569;
    font-size: 9.5pt;
  }
  .legend {
    display: flex;
    gap: 10px;
    flex-wrap: wrap;
    background: #f8fafc;
    border: 1px solid #cbd5e1;
    border-radius: 6px;
    padding: 8px 12px;
    margin-bottom: 14px;
    font-size: 9pt;
  }
  .legend-item { display: flex; align-items: center; gap: 6px; font-weight: 600; }
  .badge {
    display: inline-block;
    padding: 2px 8px;
    border-radius: 4px;
    font-size: 8pt;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.3px;
  }
  .badge-base { background: #dbeafe; color: #1e40af; border: 1px solid #93c5fd; }
  .badge-mod  { background: #f3e8ff; color: #6b21a8; border: 1px solid #d8b4fe; }
  .badge-new  { background: #d1fae5; color: #065f46; border: 1px solid #6ee7b7; }
  .badge-diag { background: #fef3c7; color: #92400e; border: 1px solid #fcd34d; }

  .card {
    border-radius: 7px;
    padding: 10px 13px;
    margin-bottom: 11px;
    page-break-inside: avoid;
    break-inside: avoid;
  }
  .card-base { background: #ffffff; border: 1px solid #cbd5e1; border-left: 5px solid #2563eb; }
  .card-mod  { background: #faf5ff; border: 1px solid #d8b4fe; border-left: 5px solid #9333ea; }
  .card-new  { background: #ecfdf5; border: 1px solid #6ee7b7; border-left: 5px solid #059669; }
  .card-diag { background: #fffbeb; border: 1px solid #fcd34d; border-left: 5px solid #d97706; }

  .card-top {
    display: flex;
    justify-content: space-between;
    align-items: center;
    margin-bottom: 4px;
    gap: 8px;
  }
  .eq-title {
    font-weight: 700;
    font-size: 10.8pt;
    color: #0f172a;
  }
  .eq-box {
    background: rgba(255,255,255,0.88);
    border: 1px solid #e2e8f0;
    border-radius: 5px;
    padding: 6px 8px;
    margin: 6px 0;
    text-align: center;
    overflow-x: hidden;
  }
  .eq-box svg { max-width: 100%; height: auto; max-height: 64px; }
  .how { margin: 4px 0; font-size: 9.6pt; color: #1e293b; }
  .meta-row {
    display: flex;
    justify-content: space-between;
    flex-wrap: wrap;
    gap: 6px;
    margin-top: 5px;
    padding-top: 5px;
    border-top: 1px dashed #cbd5e1;
    font-size: 8.6pt;
    color: #475569;
  }
  .code-ref { font-family: Consolas, "Courier New", monospace; color: #0f172a; background: #f1f5f9; padding: 1px 5px; border-radius: 3px; }

  .worked-box {
    background: #f0f9ff;
    border: 2px solid #0284c7;
    border-radius: 8px;
    padding: 12px 14px;
    margin-top: 14px;
    page-break-inside: avoid;
    break-inside: avoid;
  }
  .worked-box h2 { margin: 0 0 6px 0; font-size: 12pt; color: #0369a1; }
  table.num-table {
    width: 100%;
    border-collapse: collapse;
    margin-top: 6px;
    font-size: 9.2pt;
    background: #ffffff;
  }
  table.num-table th, table.num-table td {
    border: 1px solid #bae6fd;
    padding: 5px 8px;
    text-align: left;
  }
  table.num-table th { background: #e0f2fe; color: #0c4a6e; }
  .test-cmd {
    background: #0f172a;
    color: #e2e8f0;
    font-family: Consolas, monospace;
    font-size: 8.5pt;
    padding: 8px 10px;
    border-radius: 5px;
    margin-top: 8px;
    white-space: pre-wrap;
  }
</style>
</head>
<body>

<div class="header">
  <h1>Complete Equation Guide &amp; Verification Reference</h1>
  <p>Paper: <em>Fixed and Joint Optical RIS&ndash;Friendly Jamming Control for Secure Visible Light Communication: A Matched Training-Budget Study</em><br>
  Source: <code>manuscript/research_draft_v2/main.tex</code> &bull; Verified against live Python implementation (<code>vlc/*.py</code>)</p>
</div>

<div class="legend">
  <div class="legend-item"><span class="badge badge-base">Baseline (2024)</span> Inherited from Liu et al. (2024)</div>
  <div class="legend-item"><span class="badge badge-mod">Modified</span> Clarified L1 Cost Interpretation</div>
  <div class="legend-item"><span class="badge badge-new">Newly Added (RIS)</span> Our Optical RIS &amp; DRL Parity</div>
  <div class="legend-item"><span class="badge badge-diag">Newly Added (4-PAM)</span> Consistent Physical Diagnostic</div>
</div>

__CARDS__

<div class="worked-box">
  <h2>Worked Numerical Check (For Re-Testing Your Equations)</h2>
  <p style="margin:0 0 6px 0; font-size:9.5pt;">
    Evaluated directly from <code>RISEnvironment</code> at nominal coordinates:
    <strong>Alice</strong>=(2.5, 2.5, 3.0) m, <strong>Bob</strong>=(1.8, 1.6, 0.85) m, <strong>Eve</strong>=(3.2, 3.4, 0.85) m, <strong>RIS</strong>=(2.5, 0.25, 2.6) m,
    using the discrete optimal jammer vector <code>w = [0.0, 0.0, -0.5, 1.0]</code> (L1 cost <code>E = 1.5</code>):
  </p>
  <table class="num-table">
    <thead>
      <tr>
        <th>Metric</th>
        <th>q = 0 (No RIS / Direct Only)</th>
        <th>q = 1 (Aim Alice &rarr; Bob)</th>
        <th>Change / Interpretation</th>
      </tr>
    </thead>
    <tbody>
      <tr>
        <td><strong>Effective h<sub>AB</sub></strong> (Eq. 2&ndash;3)</td>
        <td>2.718266 &times; 10<sup>&minus;5</sup> A/W</td>
        <td><strong>3.353812 &times; 10<sup>&minus;5</sup> A/W</strong></td>
        <td><strong>+23.38%</strong> optical gain boost at Bob</td>
      </tr>
      <tr>
        <td><strong>Effective h<sub>AE</sub></strong> (Eq. 2&ndash;3)</td>
        <td>2.718266 &times; 10<sup>&minus;5</sup> A/W</td>
        <td>2.718266 &times; 10<sup>&minus;5</sup> A/W</td>
        <td>Unchanged (facets aimed at Bob)</td>
      </tr>
      <tr>
        <td><strong>Secrecy Metric R<sub>s</sub></strong> (Eq. 4&ndash;5)</td>
        <td>1.311868 bps/Hz</td>
        <td><strong>1.595914 bps/Hz</strong></td>
        <td><strong>+0.284046 bps/Hz</strong> secrecy gain</td>
      </tr>
      <tr>
        <td><strong>Bob BER p<sub>B</sub></strong> (Eq. 6)</td>
        <td>0.0 (float underflow)</td>
        <td>0.0 (float underflow)</td>
        <td><code>erfc(&radic;SNR) &lt; 10<sup>-308</sup></code> in 64-bit float</td>
      </tr>
      <tr>
        <td><strong>L1 Jammer Cost E</strong> (Eq. 7)</td>
        <td>1.5000</td>
        <td>1.5000</td>
        <td>|0| + |0| + |&minus;0.5| + |1.0| = 1.5</td>
      </tr>
      <tr>
        <td><strong>System Utility U</strong> (Eq. 7)</td>
        <td>0.711868</td>
        <td><strong>0.995914</strong></td>
        <td>Exact finite-grid global optimum U*</td>
      </tr>
    </tbody>
  </table>
  <div class="test-cmd">Quick Re-Test Command (PowerShell / Python):
python -m unittest discover tests
python -c "from vlc.config import VLCConfig; from vlc.ris_environment import RISEnvironment; import numpy as np; e=RISEnvironment(VLCConfig(model='paper',energy_model='l1',cnn_m0=11), control_mode='fixed', fixed_configuration=1); print(e.step(np.array([0.,0.,-0.5,1.]))[-1])"</div>
</div>

</body>
</html>
"""


def main():
    cards_html = []
    for eq in EQUATIONS:
        svg = render_math_svg(eq["latex"])
        card = f"""
<div class="card {eq['card_class']}">
  <div class="card-top">
    <span class="eq-title">{eq['num']}: {eq['title']}</span>
    <span class="badge {eq['tag_class']}">{eq['tag']}</span>
  </div>
  <div class="eq-box">{svg}</div>
  <div class="how"><strong>How it works:</strong> {eq['how']}</div>
  <div class="how" style="color:#0f172a; background:rgba(255,255,255,0.6); padding:4px 8px; border-radius:4px; margin-top:4px;"><strong>সহজ বাংলায়:</strong> {eq['bn']}</div>
  <div class="meta-row">
    <span><strong>Symbols:</strong> {eq['symbols']}</span>
    <span><strong>Code:</strong> <span class="code-ref">{eq['code_ref']}</span></span>
  </div>
</div>"""
        cards_html.append(card)

    html_out = HTML_TEMPLATE.replace("__CARDS__", "\n".join(cards_html))
    html_path = ROOT / "scratch" / "equation_guide.html"
    html_path.parent.mkdir(parents=True, exist_ok=True)
    html_path.write_text(html_out, encoding="utf-8")

    edge_exe = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
    if not os.path.exists(edge_exe):
        edge_exe = r"C:\Program Files\Microsoft\Edge\Application\msedge.exe"

    out_pdfs = [
        ROOT / "equation.pdf",
        ROOT / "manuscript" / "research_draft_v2" / "equation.pdf",
    ]

    for pdf_path in out_pdfs:
        cmd = [
            edge_exe,
            "--headless",
            "--disable-gpu",
            "--no-pdf-header-footer",
            f"--print-to-pdf={pdf_path}",
            html_path.as_uri(),
        ]
        res = subprocess.run(cmd, capture_output=True, text=True)
        if res.returncode != 0 or not pdf_path.exists():
            raise RuntimeError(f"Edge PDF export failed for {pdf_path}: {res.stderr}")
        print(f"Generated {pdf_path} ({pdf_path.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
