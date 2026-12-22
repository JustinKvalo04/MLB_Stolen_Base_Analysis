# Does stealing more often pay off?

**Justin Kvalo · MLB 2026 regular season · 30 clubs**

In 3,266 attempts across 252,877 eligible pitches, runners stole 2,580 bases (79.0%). The linear correlation between team attempt frequency and success was **−0.05**.

![All 30 teams by steal attempt rate and success rate](outputs/frequency_vs_success.png)

## Team rankings

Attempt frequency had a modest positive correlation with Statcast Runner Stealing Runs (**r = 0.34**). Run value includes the cost of outs and the value of holding. The data cannot tell us what would happen if a club attempted more steals.

![All 30 clubs ranked by Runner Stealing Runs](outputs/rankings.png)

## Stealing second and third

Runners succeeded on 77.9% of attempts at second and 86.1% at third. Attempts at third were much less frequent, so the higher rate may reflect which opportunities runners chose. The chart includes every club in alphabetical order.

![Success rates, counts and 95% Wilson intervals for all 30 teams](outputs/base_comparison.png)

## Sources

Download the repository and open [report.html](report.html) locally for the illustrated analysis. The [team marks](https://github.com/frertommy/team-logos) belong to their respective owners. The three original CSV files in data come from [Baseball Savant's Basestealing Run Value leaderboard](https://baseballsavant.mlb.com/leaderboard/basestealing-run-value?expanded=0&game_type=Regular&n=q&pitch_hand=all&prior_pk=All&runner_moved=All&season_end=2026&season_start=2026&sortColumn=r_sec_minus_prim_lead_sbx&sortDirection=desc&split=no&target_base=All&team=&type=Batting+Team&with_team_only=1). Select Running Team, regular season, 2026, all teams and default filters. Download separately with Target Base set to All, 2B and 3B. The data cover eligible pitches in these situations only. Season box scores have broader coverage.

## Reproduce the analysis

From this folder, use Python 3.11 with the packages listed in requirements.txt.

    python -m pip install -r requirements.txt
    python analysis.py

The script works offline once dependencies are installed. It checks for 30 unique clubs per export, verifies the season and target, reproduces Statcast's attempt rates and reconciles the two splits against the combined file for every team. It regenerates the charts and four CSV tables in outputs. The written interpretation in the report is specific to this snapshot.

## Reading the tables

- teams_all.csv, teams_2B.csv and teams_3B.csv rank clubs by attempts per eligible pitch. All rates are fractions. Multiply by 100 for percentages.
- attempts = n_sb + n_cs. Divide by n_init for attempt_rate. Divide n_sb by attempts for success_rate. low95 and high95 give approximate Wilson limits for success.
- standardized_rate applies the MLB opportunity mix to each team's separate attempt rates. This lets clubs face the same proportion of opportunities at each base.
- runs comes directly from runs_stolen_on_running_act. It includes the value of holds, pickoffs and balks in addition to steal outcomes.
- league.csv pools counts for MLB rates. Pearson correlations give each club equal weight. The 2B and 3B rows partition the combined row.
