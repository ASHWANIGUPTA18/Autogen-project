# AutoGen Multi-Agent Content Creator System

A multi-agent system built with AutoGen for automating content creation workflows across social media platforms.

## Features

- **YouTube → Twitter Cross-Poster**: Automatically promote YouTube videos on Twitter/X
- **Instagram DM Manager**: Classify and auto-reply to Instagram DMs
- **Reddit Idea Finder**: Discover content ideas from Reddit discussions
- **Content Scheduler**: Manage posting schedules across platforms
- **Research Crawler**: Conduct web research for content creation

## Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                    Manager Agent (Orchestrator)              │
│  Receives goals → Breaks into subtasks → Delegates → Reports │
└─────────────────────────────────────────────────────────────┘
                              │
        ┌─────────────────────┼─────────────────────┐
        │                     │                     │
        ▼                     ▼                     ▼
┌───────────────┐    ┌───────────────┐    ┌───────────────┐
│  YouTube →    │    │  Instagram    │    │    Reddit     │
│  Twitter      │    │  DM Agent     │    │  Idea Agent   │
│  Agent        │    │               │    │               │
└───────────────┘    └───────────────┘    └───────────────┘
        │                     │                     │
        ▼                     ▼                     ▼
┌───────────────┐    ┌───────────────┐    ┌───────────────┐
│  Scheduler    │    │   Research    │    │    Tools      │
│  Agent        │    │  Crawler      │    │  (API calls)  │
│               │    │  Agent        │    │               │
└───────────────┘    └───────────────┘    └───────────────┘
```

## Setup

### 1. Create Virtual Environment

```bash
cd "Autogen project"
python -m venv "autogen project"
```

### 2. Activate Virtual Environment

**Windows (PowerShell):**
```powershell
& ".\autogen project\Scripts\Activate.ps1"
```

**Windows (CMD):**
```cmd
".\autogen project\Scripts\activate.bat"
```

**macOS/Linux:**
```bash
source "./autogen project/bin/activate"
```

### 3. Install Dependencies

```bash
pip install pyautogen python-dotenv praw tweepy google-api-python-client requests beautifulsoup4 schedule
```

### 4. Configure API Keys

1. Copy `.env.example` to `.env`:
   ```bash
   cp ".env.example" ".env"
   ```

2. Edit `.env` and fill in your API keys:
   - **OpenAI API Key**: For LLM capabilities
   - **YouTube Data API Key**: For fetching videos
   - **Twitter/X API Keys**: For posting tweets
   - **Instagram Graph API**: For managing DMs
   - **Reddit API**: For finding content ideas
   - **SerpAPI (optional)**: For web search

## Usage

### Interactive Mode (Default)

```bash
python main.py
```

Commands available in interactive mode:
- `daily` - Run daily automation routine
- `weekly [niche]` - Run weekly planning
- `promote` - Promote latest YouTube video
- `dms` - Process Instagram DMs
- `ideas [topic]` - Find content ideas from Reddit
- `research [topic]` - Research a topic
- `schedule` - Show content schedule
- `help` - Show all commands
- `quit` - Exit

### CLI Mode

```bash
# Run daily routine
python main.py --daily

# Run weekly planning
python main.py --weekly "AI content creation"

# Run specific task
python main.py --task "promote my latest video on twitter"

# Check configuration
python main.py --check-config
```

## Project Structure

```
autogen project/
├── config/
│   ├── __init__.py
│   └── settings.py          # Configuration management
├── tools/
│   ├── __init__.py
│   ├── youtube_tools.py     # YouTube API wrapper
│   ├── twitter_tools.py     # Twitter/X API wrapper
│   ├── instagram_tools.py   # Instagram API wrapper
│   ├── reddit_tools.py      # Reddit API wrapper
│   ├── crawler_tools.py     # Web crawler tools
│   └── scheduler_tools.py   # Content scheduling tools
├── agents/
│   ├── __init__.py
│   ├── base_agent.py        # Base agent configuration
│   ├── youtube_twitter_agent.py
│   ├── instagram_agent.py
│   ├── reddit_agent.py
│   ├── scheduler_agent.py
│   ├── crawler_agent.py
│   └── manager_agent.py     # Orchestrator agent
├── data/
│   └── schedule.json        # Persisted schedule data
├── main.py                  # Entry point
├── .env.example             # Environment variables template
└── README.md
```

## Workflows

### Daily Routine
1. Process Instagram DMs (classify, auto-reply to FAQs)
2. Check for new YouTube videos to promote
3. Review the day's scheduled posts

### Weekly Planning
1. Find content ideas from Reddit
2. Research trending topics
3. Generate a weekly content schedule

### Video Promotion Flow
1. Detect new video upload
2. Generate tweet variations
3. Post initial tweet (or save as draft)
4. Schedule follow-up promotional tweets

## Autonomy Levels

Configure in `.env`:

- `AUTO_POST_TWEETS=false` - If true, tweets are posted automatically
- `AUTO_REPLY_DMS=false` - If true, FAQ DMs are auto-replied

**Recommended**: Keep both `false` initially, review outputs, then enable as you gain confidence.

## Extending the System

### Adding a New Agent

1. Create a new agent file in `agents/`
2. Inherit from `BaseContentAgent`
3. Define the system prompt in `base_agent.py` PROMPTS dict
4. Implement `get_tools()` and `get_tool_schemas()`
5. Register in `agents/__init__.py`
6. Add handling in `ManagerAgent.handle_task()`

### Adding New Tools

1. Create tool functions in the appropriate `tools/` file
2. Register in the relevant agent's `get_tools()`
3. Add JSON schema in `get_tool_schemas()`

## License

MIT License
