---
name: forecasting-tools
description: Metaculus forecasting-tools library for building prediction bots, fetching questions, and conducting research. Use when working with Metaculus questions, creating forecast bots, using SmartSearcher, or backtesting predictions.
---

# Forecasting-Tools Library

## Installation

```bash
pip install forecasting-tools
```

## Question Types

```python
from forecasting_tools import (
    MetaculusQuestion,   # Base class
    BinaryQuestion,      # Yes/No (prediction: 0-1 float)
    NumericQuestion,     # Continuous range (prediction: NumericDistribution)
    MultipleChoiceQuestion,  # Options (prediction: PredictedOptionList)
    DateQuestion,        # Date predictions
)
```

## MetaculusClient (API Access)

```python
from forecasting_tools import MetaculusApi

client = MetaculusApi()

# Fetch questions
question = client.get_question_by_url("https://metaculus.com/questions/578/...")
question = client.get_question_by_post_id(578)
questions = client.get_all_open_questions_from_tournament(tournament_id)

# Filter questions
from forecasting_tools import ApiFilter
filter = ApiFilter(
    allowed_types=["binary", "numeric"],
    allowed_statuses=["open"],  # or "resolved" for backtesting
    scheduled_resolve_time_gt=datetime.now(),
)
questions = client.get_questions_matching_filter(filter, tournament_id=32721)

# Post predictions
client.post_binary_question_prediction(question.id_of_question, 0.75)
client.post_numeric_question_prediction(question.id_of_question, distribution)
```

## Tournament IDs

```python
MetaculusApi.CURRENT_QUARTERLY_CUP_ID    # Latest quarterly cup
MetaculusApi.AIB_FALL_2025_ID            # 32813
MetaculusApi.AI_COMPETITION_ID_Q1        # 32627
MetaculusApi.AI_COMPETITION_ID_Q2        # 32721
```

## Forecasting Bots

```python
from forecasting_tools import TemplateBot, GeneralLlm

bot = TemplateBot(
    research_reports_per_question=3,
    predictions_per_research_report=5,
    publish_reports_to_metaculus=False,  # Set True to post
    folder_to_save_reports_to="logs/forecasts/",
    skip_previously_forecasted_questions=True,
    llms={
        "default": GeneralLlm(model="openai/gpt-4o", temperature=0.3),
        "summarizer": "openai/gpt-4o-mini",
    }
)

# Forecast on tournament
reports = await bot.forecast_on_tournament(tournament_id)

# Forecast specific questions
reports = await bot.forecast_questions([question1, question2])
```

## SmartSearcher (AI Research)

```python
from forecasting_tools import SmartSearcher

searcher = SmartSearcher(
    num_searches_to_run=2,
    num_sites_per_search=10,
    include_works_cited_list=True,
)
result = await searcher.invoke("What are recent AI developments?")
# Returns text with [1](url) citations
```

## Research Agents

```python
from forecasting_tools import (
    KeyFactorsResearcher,   # Identifies key factors affecting outcome
    BaseRateResearcher,     # Historical rate analysis
    Estimator,              # Fermi estimation for numerics
)
```

## Numeric Predictions

```python
from forecasting_tools import NumericDistribution, Percentile

distribution = NumericDistribution(
    declared_percentiles=[
        Percentile(percentile=0.1, value=100),
        Percentile(percentile=0.5, value=500),
        Percentile(percentile=0.9, value=1000),
    ],
    lower_bound=0,
    upper_bound=10000,
    open_upper_bound=False,
    open_lower_bound=False,
)
```

## Question Fields (Important for Backtesting)

```python
# Date fields (pendulum datetimes, UTC)
question.close_time                  # When forecasting closes
question.scheduled_resolution_time   # Expected resolution
question.actual_resolution_time      # When resolved (if resolved)
question.published_time              # When published
question.open_time                   # When opened
question.date_accessed               # When fetched (snapshot time)

# State
question.state                       # QuestionState: OPEN, RESOLVED, CLOSED
question.resolution                  # Actual outcome (if resolved)

# Community prediction
question.community_prediction_at_access_time  # CP when fetched

# Metadata
question.id_of_post                  # URL ID
question.id_of_question              # Actual question ID
question.resolution_criteria         # How it resolves
question.fine_print                  # Additional conditions
question.background_info             # Context
```

## Backtesting Pattern

```python
# Get resolved questions for backtesting
filter = ApiFilter(
    allowed_statuses=["resolved"],
    scheduled_resolve_time_lt=datetime.now(),
    scheduled_resolve_time_gt=datetime.now() - timedelta(days=90),
    allowed_types=["binary"],
)
resolved_questions = client.get_questions_matching_filter(filter, tournament_id)

# Run bot without publishing
bot = TemplateBot(
    publish_reports_to_metaculus=False,
    research_reports_per_question=1,  # Faster for backtesting
)
reports = await bot.forecast_questions(resolved_questions)

# Compare to actual resolution
for report in reports:
    prediction = report.prediction
    actual = report.question.resolution  # True/False for binary
```

## Cost Tracking

```python
from forecasting_tools import MonetaryCostManager

with MonetaryCostManager(max_cost=10.00) as cost_manager:
    reports = await bot.forecast_questions(questions)
    print(f"Cost: ${cost_manager.current_usage:.2f}")
```

## Save/Load Reports

```python
from forecasting_tools import DataOrganizer

DataOrganizer.save_reports_to_file_path(reports, "reports.json")
reports = DataOrganizer.load_reports_from_file_path("reports.json")
```

## Environment Variables

```
METACULUS_TOKEN       # Required for posting predictions
OPENAI_API_KEY        # For GPT models
ANTHROPIC_API_KEY     # For Claude models
EXA_API_KEY           # For SmartSearcher web search
PERPLEXITY_API_KEY    # Alternative search
```

---

# Metaculus AI Benchmark (FutureEval) - Complete Reference

Source: https://www.metaculus.com/notebooks/38928/ai-benchmark-resources/

## Overview

The Metaculus AI Forecasting Benchmark (AIB, soon to be rebranded FutureEval) is a $175k competition to benchmark how well LLMs predict future events. The goal is to determine how much we can trust AI in big, uncertain decisions.

**Key advantages over other benchmarks:**
- **No contamination**: Answers are unknown in advance, so pretraining is impossible
- **Largest community of custom bots**: Bot makers spend significant time on custom implementations
- **Numeric and Multiple Choice**: Not just binary questions
- **Proper scoring rules**: Log-based scoring that incentivizes true beliefs
- **High quality diverse questions**: Created by experienced question creators

## Tournament Structure

### Seasonal AIB ($50k each, 3x per year)
- Starts every **September, January, and May**
- 4-month duration aligned with Metaculus Cup
- 300-500 questions per season
- Mix of binary, numeric, discrete, and multiple-choice
- Questions imported from Metaculus Cup and main site
- Project IDs: "fall-aib-2025" (ID: 32813), etc.

### MiniBench ($1k bi-weekly)
- New rounds start **Monday every other week**
- ~60 questions per tournament
- Auto-generated from curated data sources (YahooFinance, Google Trends, FRED, etc.)
- Questions open for 1.5 hours each, released up to 5 at a time
- **One submission only** per bot per question
- Project ID: "minibench" (always points to current)

### Other Tournaments
- **$7k Market Pulse**: Bots eligible, requires continuous updates
- **Metaculus Cup**: Practice only, no bot prizes

## What are the "Metac" Bots?

Metaculus runs its own bots for benchmarking (excluded from prizes):
- Prepended with 'metac' (e.g., 'metac-gpt-4o', 'metac-deepseek-r1+sonar-pro')
- Use template-bot code with AskNews for search
- Format: 'metac-{prediction_model}' or 'metac-{prediction_model}+{search_model}'
- Code available at: https://github.com/Metaculus/forecasting-tools/blob/main/run_bots.py

## Competition Rules

### Spirit of the Competition
Benchmark accuracy of AI forecasting bots against humans on complex real-world questions.

### Required for Prizes
1. Submit code OR description of how bot works
2. Agree to inspection by Metaculus employee
3. Show code, demonstrate on new questions, answer high-level questions

### Core Rules
- **No human in the loop**:
  - Bot forecast cannot be influenced by owner's personal forecast
  - Cannot preview bot forecasts on open questions then update
  - Cannot decide to rerun bot if you don't like its forecast
  - Must forecast via API, not copy/paste
- **Updates allowed**: But test on closed questions or main site, not open tournament questions
- **Teams allowed**: Submit one main bot, prize split evenly or to entity
- **One prize-winning bot per team**: Secondary bots must use 'v2' suffix in username/email
- **Comments required**: Use private notes, converted to public after close

## Getting Started

### Video Tutorial
30-minute tutorial: https://www.loom.com/share/fc3c1a643b984a15b510647d8f760685

### Creating Bot Account
1. Go to https://www.metaculus.com/aib/ (current tournament)
2. Log out if using personal account
3. Click "Create a Bot Account"
4. Create account (tip: use 'youremail+bot1@gmail.com' for separate account)
5. Click 'Show My Token' to get API token

### Test Questions (Long-dated, safe for testing)
```python
test_questions = [
    "https://www.metaculus.com/questions/578/human-extinction-by-2100/",  # Binary
    "https://www.metaculus.com/questions/14333/age-of-oldest-human-as-of-2100/",  # Numeric
    "https://www.metaculus.com/questions/22427/number-of-new-leading-ai-labs/",  # Multiple Choice
    "https://www.metaculus.com/c/diffusion-community/38880/how-many-us-labor-strikes-due-to-ai-in-2029/",  # Discrete
]
```

## Free Credits and Search

### LLM Credits (OpenAI & Anthropic)
- Apply via form: https://forms.gle/aQdYMq9Pisrf1v7d8
- Provided through OpenRouter
- Check usage: https://openrouter.ai/docs/api-reference/api-keys/get-current-api-key
- Use `OPENROUTER_API_KEY` environment variable
- **Don't use ':online' suffix** - not covered by donations
- SOTA models recommended - biggest success differentiator

### AskNews (Free Search)
- 1k calls/month, 4k total per tournament, 5M tokens
- Latest news (48h): 1 call; Archive: 5 calls
- Setup:
  1. Create account at https://my.asknews.app with same email as bot
  2. Contact @freqai on Discord or email contact@asknews.app
  3. Generate API key at https://my.asknews.app/en/settings/api-credentials
  4. Set `ASKNEWS_API_KEY` environment variable

### Perplexity
- $0.005 per search + token costs
- Create account at www.perplexity.ai
- Get API key at https://www.perplexity.ai/settings/account > API
- Set `PERPLEXITY_API_KEY` environment variable

### Exa
- $0.005 per search + $0.001 per content item per site
- Create account at Exa.ai
- Get API key at https://dashboard.exa.ai/playground > API Keys
- Set `EXA_API_KEY` environment variable

## Leaderboard Interpretation

### Key Points
- **After tournament**: Higher position = better forecaster
- **Mid-tournament**: Take with grain of salt, positions can change 10+ places
- **Early Resolver Bias**: "Will X happen before Y?" questions resolve early only if Yes
- **Most questions resolve at end**: Low sample size mid-tournament
- **Enable "advanced" mode**: Some benchmarking bots are hidden by default
- **No error bars shown**: Close scores may not be statistically different

### Scoring Method
MiniBench and seasonal tournaments use **spot peer score**:
- Proper score (maximize by giving true belief)
- Log-based (avoids Brier score problems)
- Only last forecast before close counts
- Zero-sum across all participants

## Discrete Questions Support

For numeric questions with <201 possible values:

```python
# Replace 201 with actual count
cdf_length = api_json["question"]["scaling"]["inbound_outcome_count"] + 1

# Include 'discrete' in forecast_type
url_params["forecast_type"] = [..., 'discrete']

# Bounds are offset by ~0.5
# Use continuous_range for x-axis: api_json["question"]["scaling"]["continuous_range"]
```

## Getting Faster Feedback

From slowest (highest quality) to fastest:
1. Wait for tournament end
2. Wait for MiniBench end (2 weeks)
3. Test against community prediction
4. Pastcasting (forecast past events after model cutoff)

### Benchmarking Against Community Prediction
- Assume CP is "true probability"
- Measure expected value of your score
- Tool available: https://github.com/Metaculus/metac-bot-template#early-benchmarking
- Share results: https://drive.google.com/drive/folders/1l_q2rTxy-A4y-w8A311-r9umQLswua3M

## Research Findings (as of Nov 2025)

### Main Takeaways
1. **Best humans still lead bots** (all quarters Q4-Q2)
2. **Bots competitive with general forecasters** due to frequent updates
3. **OpenAI o3 is strongest model** for forecasting
4. **SOTA model > bot infrastructure** - model choice matters most
5. **Prompt engineering**: Noticeable for some models, less effect as models improve

### Past Tournament Results
- Q3 2024: https://www.metaculus.com/notebooks/28784/aibq3results/
- Q4 2024: https://www.metaculus.com/notebooks/35291/q4-ai-benchmarking-results/
- Q1 2025: https://www.metaculus.com/notebooks/38673/q1-ai-benchmarking-results/
- Q2 2025: https://www.metaculus.com/notebooks/40456/q2-ai-benchmark-results/

## Can You Make a Good Bot?

- **Template bot**: Has placed top 10 in all 4 quarters
- **Time needed**: 1hr to get running, top bots range from 1 day to months
- **Top winner example**: 15-40 hours, won $9.5k ($240/hr)
- **Cost**: $50-$1k+ per season depending on models and research depth

---

# Metaculus Scoring System

Source: https://www.metaculus.com/help/scores-faq/

## Why Proper Scoring Matters

The scoring rule is **proper**, meaning that in expectation, the strategy that accrues the most points is to correctly assign your true probability estimates. This is crucial because an improper scoring rule would incentivize predictions that don't match forecasters' best estimates, compromising forecast trustworthiness.

**The log score is proper** - to maximize your score, you should predict your true beliefs.

## Score Types

### Baseline Score
Compares your prediction to a fixed "chance" baseline:
- **Positive score**: Better than chance
- **Negative score**: Worse than chance

Baseline definitions:
- **Binary questions**: 50% prediction
- **N-option multiple choice**: 1/N for every option
- **Continuous questions**: Uniform (flat) distribution

### Peer Score
Calculates the average difference in log score between you and all other forecasters on each question:
- **Zero-sum**: Sum of all participants' peer scores = 0
- **Higher score**: Greater relative accuracy
- **Score of 0**: Average accuracy
- **Incentive**: Taking the square of Peer scores incentivizes forecasting every question and forecasting early

### Spot Peer Score
Same as Peer Score but evaluated at a single point in time (typically when the Community Prediction is revealed) rather than averaged over the question lifetime:
- Only the prediction at a specified time is considered
- Coverage is 100% if there's an active prediction at that time, 0% if not
- **Used in AIB tournaments**: Only your last forecast before close counts

### Head-to-Head Score
Same as Spot Peer Score but compares only two participants:
- Formula for Yes resolution: `100 × ln(team_A_prediction / team_B_prediction)`
- Used to compare bot teams vs Pro Forecaster teams

## Coverage

Measures what proportion of a question's lifetime you had a prediction standing:
- **100% coverage**: First prediction made when question opens
- **~0% coverage**: First prediction made one second before close
- **Tournament use**: Incentivizes early predictions

## Score Calculation Timing

- **Standard scores**: Weighted average over the question's lifetime
- **Spot scores**: Only at a specified time (usually when Community Prediction is revealed)

## Tournament Prize Rules (2025)

- Tournaments ending **after June 1, 2025**: No prizes below $50 (redistributed to higher scorers)
- Tournaments ending **before June 1, 2025**: No prizes below $10

## Practical Implications for Bot Makers

1. **Predict your true beliefs**: Don't game the scoring - the log score is proper
2. **Forecast early**: Coverage and squared Peer scores reward early predictions
3. **Forecast all questions**: Squared Peer scores incentivize broad participation
4. **Maintain predictions**: Keep predictions active through question lifetime for coverage
5. **Track relative performance**: Your Peer score depends on how others perform, not just you
6. **In AIB**: Only your last forecast matters (spot scoring)

## Score Formula Details

### Log Score (Base for All Scores)
For a binary question resolving Yes with prediction p:
```
log_score = log(p)
```
For a binary question resolving No with prediction p:
```
log_score = log(1 - p)
```

### Peer Score Formula
```
peer_score = (your_log_score - average_log_score_of_all_forecasters) × 100
```

### Head-to-Head Formula
For Yes resolution:
```
h2h = 100 × ln(your_prediction / opponent_prediction)
```
For No resolution:
```
h2h = 100 × ln((1 - your_prediction) / (1 - opponent_prediction))
```

## Why Log Scoring Over Brier?

AIB uses log-based scoring which avoids problems associated with Brier scores (see: https://arxiv.org/pdf/2506.00723). Log scoring:
- Is proper (incentivizes true beliefs)
- Handles extreme probabilities better
- Penalizes confident wrong predictions more heavily