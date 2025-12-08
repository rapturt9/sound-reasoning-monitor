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