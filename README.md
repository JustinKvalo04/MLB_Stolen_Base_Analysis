# Does stealing more often pay off?

**Justin Kvalo · MLB 2025 regular season · 30 clubs**

Tampa Bay ran most often. The Mets created the most value, stealing 126 bases in 130 attempts in the Statcast sample. Across all 30 teams, the correlation between attempt rate and success rate was just **0.02**.

![All 30 teams by steal attempt rate and success rate](https://raw.githubusercontent.com/JustinKvalo04/MLB_Stolen_Base_Analysis/1b3599ad94b098efb933ac0ee28fb020070d04bd/outputs/frequency_vs_success.png)

## Team rankings

![MLB teams ranked by Runner Stealing Runs, with the Brewers highlighted](outputs/rankings.png)

## Stealing second and third

![Five teams with success rates and 95% Wilson intervals by target base](outputs/base_comparison.png)

## Sources

Download the repository and open [report.html](report.html) locally for the illustrated analysis. The [team marks](https://github.com/frertommy/team-logos) belong to their respective owners. The three original CSV files in data come from [Baseball Savant's Basestealing Run Value leaderboard](https://baseballsavant.mlb.com/leaderboard/basestealing-run-value?expanded=0&game_type=Regular&n=q&pitch_hand=all&prior_pk=All&runner_moved=All&season_end=2025&season_start=2025&sortColumn=r_sec_minus_prim_lead_sbx&sortDirection=desc&split=no&target_base=All&team=&type=Batting+Team&with_team_only=1). Select Running Team, regular season, 2025, all teams and default filters. Download separately with Target Base set to All, 2B and 3B. The data cover eligible pitches in these situations only. Season box scores have broader coverage.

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
