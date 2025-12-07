"""
AutoGen Multi-Agent Content Creator System
Main entry point and CLI interface.
"""

import asyncio
import argparse
import json
import sys
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from config.settings import get_settings
from agents import ManagerAgent


def print_banner():
    """Print the application banner."""
    banner = """
╔══════════════════════════════════════════════════════════════╗
║     AutoGen Multi-Agent Content Creator System               ║
║     ------------------------------------------------         ║
║     Automate your social media content workflow              ║
╚══════════════════════════════════════════════════════════════╝
    """
    print(banner)


def print_result(result: dict, indent: int = 0):
    """Pretty print a result dictionary."""
    print(json.dumps(result, indent=2, default=str))


async def run_task(task: str):
    """Run a single task through the manager agent."""
    print(f"\n🚀 Running task: {task}\n")
    print("-" * 50)
    
    manager = ManagerAgent()
    result = await manager.handle_task(task)
    
    print("\n📊 Results:")
    print("-" * 50)
    print(f"\n{result.get('summary', 'No summary available')}\n")
    
    # Print detailed results if verbose
    if result.get("actions"):
        print("\n📋 Detailed Actions:")
        for action in result["actions"]:
            agent = action.get("agent", "unknown")
            print(f"\n  Agent: {agent}")
            if "result" in action:
                res = action["result"]
                if res.get("status"):
                    print(f"  Status: {res['status']}")


async def run_daily_routine():
    """Run the daily automation routine."""
    print("\n🌅 Running Daily Routine...\n")
    print("-" * 50)
    
    manager = ManagerAgent()
    result = await manager.run_daily_routine()
    
    print("\n📊 Daily Routine Summary:")
    print("-" * 50)
    print(f"\n{result.get('summary', 'No summary available')}\n")


async def run_weekly_planning(niche: str = "content creation"):
    """Run weekly content planning."""
    print(f"\n📅 Running Weekly Planning for niche: {niche}\n")
    print("-" * 50)
    
    manager = ManagerAgent()
    result = await manager.run_weekly_planning(niche)
    
    print("\n📊 Weekly Planning Summary:")
    print("-" * 50)
    print(f"\n{result.get('summary', 'No summary available')}\n")


async def interactive_mode():
    """Run in interactive mode."""
    print_banner()
    print("\n💬 Interactive Mode")
    print("Type your commands or 'help' for options, 'quit' to exit.\n")
    
    manager = ManagerAgent()
    
    commands = {
        "help": "Show available commands",
        "daily": "Run daily automation routine",
        "weekly [niche]": "Run weekly planning for a niche",
        "promote": "Promote latest YouTube video",
        "dms": "Process Instagram DMs",
        "ideas [topic]": "Find content ideas from Reddit",
        "research [topic]": "Research a topic",
        "schedule": "Show content schedule",
        "quit": "Exit the program",
    }
    
    while True:
        try:
            user_input = input("\n🤖 > ").strip()
            
            if not user_input:
                continue
            
            parts = user_input.split(maxsplit=1)
            command = parts[0].lower()
            args = parts[1] if len(parts) > 1 else ""
            
            if command == "quit" or command == "exit":
                print("\n👋 Goodbye!")
                break
            
            elif command == "help":
                print("\n📚 Available Commands:")
                for cmd, desc in commands.items():
                    print(f"  {cmd:<20} - {desc}")
            
            elif command == "daily":
                await run_daily_routine()
            
            elif command == "weekly":
                niche = args if args else "content creation"
                await run_weekly_planning(niche)
            
            elif command == "promote":
                await run_task("promote my latest youtube video on twitter")
            
            elif command == "dms":
                await run_task("process instagram dms")
            
            elif command == "ideas":
                topic = args if args else "AI and technology"
                await run_task(f"find reddit content ideas about {topic}")
            
            elif command == "research":
                topic = args if args else "content creation trends"
                await run_task(f"research {topic}")
            
            elif command == "schedule":
                await run_task("show my content schedule")
            
            else:
                # Treat as a natural language task
                await run_task(user_input)
        
        except KeyboardInterrupt:
            print("\n\n👋 Goodbye!")
            break
        except Exception as e:
            print(f"\n❌ Error: {e}")


def check_configuration():
    """Check if required configuration is set."""
    settings = get_settings()
    
    warnings = []
    
    if not settings.llm.api_key:
        warnings.append("⚠️  OPENAI_API_KEY is not set - LLM features will not work")
    
    if not settings.youtube.api_key:
        warnings.append("⚠️  YOUTUBE_API_KEY is not set - YouTube features will not work")
    
    if not settings.twitter.api_key:
        warnings.append("⚠️  Twitter API keys are not set - Twitter features will not work")
    
    if not settings.reddit.client_id:
        warnings.append("⚠️  Reddit API credentials are not set - Reddit features will not work")
    
    if warnings:
        print("\n⚠️  Configuration Warnings:")
        for warning in warnings:
            print(f"   {warning}")
        print("\n   Copy .env.example to .env and fill in your API keys.\n")


def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(
        description="AutoGen Multi-Agent Content Creator System",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python main.py                           # Interactive mode
  python main.py --daily                   # Run daily routine
  python main.py --weekly "AI content"     # Run weekly planning
  python main.py --task "promote video"    # Run specific task
        """
    )
    
    parser.add_argument(
        "--task", "-t",
        type=str,
        help="Run a specific task"
    )
    
    parser.add_argument(
        "--daily", "-d",
        action="store_true",
        help="Run daily automation routine"
    )
    
    parser.add_argument(
        "--weekly", "-w",
        type=str,
        nargs="?",
        const="content creation",
        help="Run weekly planning (optionally specify niche)"
    )
    
    parser.add_argument(
        "--interactive", "-i",
        action="store_true",
        help="Run in interactive mode (default)"
    )
    
    parser.add_argument(
        "--check-config",
        action="store_true",
        help="Check configuration and exit"
    )
    
    args = parser.parse_args()
    
    # Always check configuration
    check_configuration()
    
    if args.check_config:
        return
    
    # Run appropriate mode
    if args.task:
        asyncio.run(run_task(args.task))
    elif args.daily:
        asyncio.run(run_daily_routine())
    elif args.weekly:
        asyncio.run(run_weekly_planning(args.weekly))
    else:
        # Default to interactive mode
        asyncio.run(interactive_mode())


if __name__ == "__main__":
    main()
