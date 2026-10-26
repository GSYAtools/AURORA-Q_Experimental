## 7.5 Pre-declared sensitivity analyses

```latex
\subsection{Pre-declared sensitivity analyses}

Table~\ref{tab:results_sensitivity_modelling} reports the seven pre-declared modelling variants at $n=12$ and $n=16$. Changing the benign KRI threshold from $0.99$ to $0.95$ or $0.995$, or switching from neutral to role-aware impacts, leaves the optimal portfolio unchanged at both sizes: C2, C16, C4, C9, C3 at $n=12$ (tied with the C1 variant) and C2, C16, C1, C4, C9, C3 at $n=16$. The exact TCI moves by at most 0.99 percentage points and $F_0^*$ by at most 0.006075. QAOA returns 2/18 exact optima in this block, with median $Gap_F$ between 0.017961 and 0.099330. Within the precision of three seeds, the treatment recommendation is therefore not an artefact of the threshold or of the impact profile.

Table~\ref{tab:results_sensitivity_stability} summarises the same comparison as a single number: the cost, in $F_0$, of retaining the primary portfolio under each variant. The objective weights are the sensitive choice. SENS1 leaves $n=16$ unchanged but at $n=12$ replaces C9 with C1, raising TCI by 10.25 percentage points; the primary portfolio is 0.031374 worse under that objective. SENS2 changes both sizes: at $n=12$ it drops the C1/C4 pair and adds C8, lowering TCI by 16.38 percentage points (primary portfolio 0.025378 worse), and at $n=16$ it adds C8, lowering TCI by 16.38 percentage points (primary portfolio 0.012099 worse). The direction follows the weights: coverage-dominant weights buy the high-coverage C1, balanced weights buy the low-burden C8. The identity of the preferred portfolio is thus robust to the threshold and to the impact profile, but not to the objective weights. Capacity variants change the cardinality and are not directly comparable with the primary portfolios; the nested core C2/C16, C3 survives, C8 enters under $K_{\mathrm{low}}$ and C5 and C8 under $K_{\mathrm{high}}$, and exact TCI rises from 0.267770/0.435957 to 0.833628/0.889810. Greedy reaches the exact optimum in all 14 modelling cells, so none of these variants makes the landscape hard for a simple heuristic.

Table~\ref{tab:results_sensitivity_depth} reports the depth sensitivity. At $n=8$, $p=2$ reproduces the three exact hits of $p=1$. At $n=12$ it raises the hits from 1/3 to 2/3 and lowers the median $Gap_F$ from 0.040860 to 0.000000; the paired comparison is mixed, with two seeds improving and one degrading from zero to 0.038783. At $n=16$ the median falls from 0.148239 to 0.117148, again with two seeds improving and one degrading, but no run reaches the optimum and the best $p=2$ run (0.112669) is worse than the best $p=1$ run (0.073146). Circuit depth rises from 42/66/90 to 68/104/140 and median statevector optimisation time from 0.046/0.157/1.146 s to 0.231/0.668/8.947 s (a factor of 4.3 to 7.8); 2 of the three $p=2$ runs at $n=8$ and 2 of the three at $n=16$ reached the 100-evaluation cap. Extra depth therefore helps at $n=12$ and slightly at $n=16$, but it does not close the gap at the largest instance or change the classical-versus-quantum comparison.

Across the modelling block QAOA reaches 8/42 exact optima. All sensitivity comparisons use the three frozen seeds and are descriptive; with three runs per cell no significance test is reported. The $p=1$ depth values are the same three-seed subset of the ten-seed primary campaign reported in Section~\ref{sec:results}, not an independent estimate.

\begin{table}[ht]
\centering
\caption{Pre-declared modelling sensitivities at $n=12$ and $n=16$, each solved exactly on its own six-decimal QUBO. $TCI^*$ and $F_0^*$ are the exact values of the variant optimum; Hits is the number of exact QAOA hits over the three frozen seeds. SENS1 is $(0.75,0.15,0.10)$ and SENS2 is $(0.50,0.25,0.25)$. When Ties is two, the two optimal portfolios differ only by exchanging C1 and C4, except for $K_{\mathrm{low}}$ at $n=12$, where they exchange C2 and C16.}
\label{tab:results_sensitivity_modelling}
\scriptsize
\setlength{\tabcolsep}{3.5pt}
\begin{tabular}{@{}llrrlrrrr@{}}
\toprule
Sensitivity & $n$ & $K$ & Ties & Optimal portfolio & TCI$^*$ & $F_0^*$ & Hits & Median $Gap_F$ \\
\midrule
$\tau=0.95$ & 12 & 5 & 2 & C2, C16, C4, C9, C3 & $0.657031$ & $-0.142758$ & 0/3 & $0.035157$ \\
$\tau=0.95$ & 16 & 6 & 1 & C2, C16, C1, C4, C9, C3 & $0.823702$ & $-0.218388$ & 0/3 & $0.098293$ \\
\addlinespace[2pt]
$\tau=0.995$ & 12 & 5 & 2 & C2, C16, C4, C9, C3 & $0.666246$ & $-0.147225$ & 1/3 & $0.050942$ \\
$\tau=0.995$ & 16 & 6 & 1 & C2, C16, C1, C4, C9, C3 & $0.834592$ & $-0.223950$ & 0/3 & $0.099330$ \\
\addlinespace[2pt]
Role & 12 & 5 & 2 & C2, C16, C4, C9, C3 & $0.659012$ & $-0.141863$ & 1/3 & $0.017961$ \\
Role & 16 & 6 & 1 & C2, C16, C1, C4, C9, C3 & $0.825068$ & $-0.217368$ & 0/3 & $0.094388$ \\
\addlinespace[2pt]
SENS1 & 12 & 5 & 1 & C2, C16, C1, C4, C3 & $0.767911$ & $-0.371982$ & 2/3 & $0.000000$ \\
SENS1 & 16 & 6 & 1 & C2, C16, C1, C4, C9, C3 & $0.833628$ & $-0.451676$ & 0/3 & $0.167213$ \\
\addlinespace[2pt]
SENS2 & 12 & 5 & 1 & C2, C16, C9, C3, C8 & $0.501674$ & $-0.035651$ & 1/3 & $0.322459$ \\
SENS2 & 16 & 6 & 2 & C2, C16, C4, C9, C3, C8 & $0.669861$ & $-0.077178$ & 0/3 & $0.306460$ \\
\addlinespace[2pt]
$K_{\mathrm{low}}$ & 12 & 3 & 2 & C16, C3, C8 & $0.267770$ & $-0.032450$ & 1/3 & $0.020555$ \\
$K_{\mathrm{low}}$ & 16 & 4 & 1 & C2, C16, C3, C8 & $0.435957$ & $-0.084259$ & 0/3 & $0.046820$ \\
\addlinespace[2pt]
$K_{\mathrm{high}}$ & 12 & 6 & 1 & C2, C16, C1, C4, C9, C3 & $0.833628$ & $-0.223443$ & 2/3 & $0.000000$ \\
$K_{\mathrm{high}}$ & 16 & 8 & 1 & C2, C16, C1, C4, C9, C3, C5, C8 & $0.889810$ & $-0.331182$ & 0/3 & $0.066779$ \\
\bottomrule
\end{tabular}
\end{table}

\begin{table}[ht]
\centering
\caption{Stability of the primary optimal portfolio under each modelling variant. $\Delta F_0$ is the objective of the primary portfolio evaluated under the variant minus the variant optimum, so a zero entry means that the primary portfolio remains exactly optimal. The capacity variants change the cardinality, so the comparison is not defined (n/a).}
\label{tab:results_sensitivity_stability}
\small
\begin{tabular}{@{}lrr@{}}
\toprule
Sensitivity & $\Delta F_0$, $n=12$ & $\Delta F_0$, $n=16$ \\
\midrule
$\tau=0.95$ & $0.000000$ & $0.000000$ \\
$\tau=0.995$ & $0.000000$ & $0.000000$ \\
Role & $0.000000$ & $0.000000$ \\
SENS1 & $0.031374$ & $0.000000$ \\
SENS2 & $0.025378$ & $0.012099$ \\
$K_{\mathrm{low}}$ & n/a & n/a \\
$K_{\mathrm{high}}$ & n/a & n/a \\
\bottomrule
\end{tabular}
\end{table}

\begin{table}[ht]
\centering
\caption{Depth sensitivity at $n=8$, $12$ and $16$. The $p=1$ rows are the three-seed subset of the primary campaign; the $p=2$ rows were run anew with the same seeds. $P_{\mathrm{opt}}$ is the median probability mass on optimal bit strings, Depth is the circuit depth and $t_{\mathrm{opt}}$ is the median statevector optimisation time.}
\label{tab:results_sensitivity_depth}
\scriptsize
\setlength{\tabcolsep}{3.5pt}
\begin{tabular}{@{}rrrrrrrrrrr@{}}
\toprule
$n$ & $K$ & $p$ & Hits & Median $Gap_F$ & Best & Worst & TCI & $P_{\mathrm{opt}}$ & Depth & $t_{\mathrm{opt}}$ (s) \\
\midrule
8 & 3 & 1 & 3/3 & $0.000000$ & $0.000000$ & $0.000000$ & $0.329069$ & $0.011719$ & 42 & 0.046 \\
8 & 3 & 2 & 3/3 & $0.000000$ & $0.000000$ & $0.000000$ & $0.329069$ & $0.019531$ & 68 & 0.231 \\
\midrule
12 & 5 & 1 & 1/3 & $0.040860$ & $0.000000$ & $0.073629$ & $0.651488$ & $0.000000$ & 66 & 0.157 \\
12 & 5 & 2 & 2/3 & $0.000000$ & $0.000000$ & $0.038783$ & $0.665442$ & $0.000977$ & 104 & 0.668 \\
\midrule
16 & 6 & 1 & 0/3 & $0.148239$ & $0.073146$ & $0.202284$ & $0.663209$ & $0.000000$ & 90 & 1.146 \\
16 & 6 & 2 & 0/3 & $0.117148$ & $0.112669$ & $0.141795$ & $0.677164$ & $0.000000$ & 140 & 8.947 \\
\bottomrule
\end{tabular}
\end{table}
```
