"""
AutoGen Multi-Agent Content Creator System
Streamlit Dashboard
"""

import streamlit as st
import asyncio
import json
import sys
from pathlib import Path
from datetime import datetime, timedelta
import os

# Add project root to path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

# Load environment variables
from dotenv import load_dotenv
load_dotenv()

from openai import OpenAI

# Initialize OpenAI client
client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

# Page config
st.set_page_config(
    page_title="AutoGen Content Creator",
    page_icon="🤖",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS
st.markdown("""
<style>
    .main-header {
        font-size: 2.5rem;
        font-weight: 700;
        color: #1E88E5;
        margin-bottom: 0.5rem;
    }
    .sub-header {
        font-size: 1rem;
        color: #666;
        margin-bottom: 2rem;
    }
    .metric-card {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        padding: 1.5rem;
        border-radius: 10px;
        color: white;
    }
    .agent-card {
        background: #f8f9fa;
        padding: 1rem;
        border-radius: 8px;
        border-left: 4px solid #1E88E5;
        margin-bottom: 1rem;
    }
    .success-box {
        background: #d4edda;
        border: 1px solid #c3e6cb;
        border-radius: 8px;
        padding: 1rem;
        color: #155724;
    }
    .warning-box {
        background: #fff3cd;
        border: 1px solid #ffeeba;
        border-radius: 8px;
        padding: 1rem;
        color: #856404;
    }
    .stButton>button {
        width: 100%;
    }
</style>
""", unsafe_allow_html=True)


# Initialize session state
if "messages" not in st.session_state:
    st.session_state.messages = []
if "schedule" not in st.session_state:
    st.session_state.schedule = []
if "ideas" not in st.session_state:
    st.session_state.ideas = []
if "research_results" not in st.session_state:
    st.session_state.research_results = None


def call_openai(prompt: str, system_prompt: str = None) -> str:
    """Call OpenAI API with the given prompt."""
    messages = []
    if system_prompt:
        messages.append({"role": "system", "content": system_prompt})
    messages.append({"role": "user", "content": prompt})
    
    try:
        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=messages,
            temperature=0.7,
            max_tokens=2000
        )
        return response.choices[0].message.content
    except Exception as e:
        return f"Error: {str(e)}"


def generate_tweet_drafts(video_title: str, video_url: str, key_points: str = "") -> list:
    """Generate tweet drafts for a video."""
    system_prompt = """You are a viral content strategist. Generate 3 tweet variations to promote a YouTube video.

HOOK STYLES TO USE:
🔥 "The strategy no one told you about—until now."
🔥 "This shift triples your results instantly."
🔥 "You're losing growth because of this one mistake."

RULES:
- Each tweet MUST be under 280 characters
- Short, sharp, punchy—no fluff
- Include the video URL
- Add 2-3 relevant hashtags from: #contentstrategy #creatorlife #aigrowth #socialmediahacks #growthblueprint

CTA OPTIONS:
- "Want the full breakdown? Link below 👇"
- "Save this. You'll need it."

Return as JSON array: ["tweet1", "tweet2", "tweet3"]"""
    
    prompt = f"""Generate 3 viral tweet variations for this video:
    Title: {video_title}
    URL: {video_url}
    Key Points: {key_points}
    
    Styles:
    1) Curiosity hook (create FOMO)
    2) Bold claim / contrarian take
    3) Direct value proposition"""
    
    result = call_openai(prompt, system_prompt)
    try:
        # Try to parse JSON
        if "[" in result:
            start = result.index("[")
            end = result.rindex("]") + 1
            return json.loads(result[start:end])
    except:
        pass
    return [result]


def find_content_ideas(topic: str, count: int = 10) -> list:
    """Generate content ideas for a topic."""
    system_prompt = """You are a viral content strategist. Generate scroll-stopping content ideas.

USE THESE TITLE FRAMEWORKS:
🎥 "3 tactics everyone overlooks"
🎥 "The silent killer of engagement"
🎥 "How pros plan a weekly pipeline"
🎥 "What 1M+ creators do differently"
🎥 "The algorithm hack no one talks about"
🎥 "Why you're losing growth (and how to fix it)"
🎥 "The strategy no one told you about"

CONTENT ANGLES:
- Contrarian takes (challenge common beliefs)
- Behind-the-scenes secrets
- Step-by-step breakdowns
- Mistake callouts (what NOT to do)
- Comparison posts (this vs that)

Return as JSON array: [{"title": "...", "angle": "...", "key_points": ["point1", "point2", "point3"], "hook": "..."}]"""
    
    prompt = f"""Generate {count} viral content ideas about: {topic}
    
    For each idea include:
    - A scroll-stopping title (use the frameworks above)
    - The content angle
    - 3 punchy key points (no fluff)
    - A hook line to open with
    
    Make them specific, actionable, and designed to go viral."""
    
    result = call_openai(prompt, system_prompt)
    try:
        if "[" in result:
            start = result.index("[")
            end = result.rindex("]") + 1
            return json.loads(result[start:end])
    except:
        pass
    return [{"title": topic, "angle": "General", "key_points": [result]}]


def research_topic(topic: str) -> dict:
    """Research a topic and compile findings."""
    system_prompt = """You are a research assistant. Compile a comprehensive research brief on the given topic.
    Include key findings, statistics, and actionable insights for content creation."""
    
    prompt = f"""Research the topic: {topic}
    
    Provide:
    1. Summary (2-3 sentences)
    2. 5-7 Key Findings (bullet points)
    3. Relevant Statistics (if applicable)
    4. Content Angles (3 unique angles for content)
    5. Suggested Video Structure (intro, main points, conclusion)
    
    Make it actionable for a content creator."""
    
    result = call_openai(prompt, system_prompt)
    return {"topic": topic, "research": result}


def classify_dm(message: str) -> dict:
    """Classify a DM message."""
    system_prompt = """You are an Instagram DM classifier. Classify messages into categories and suggest appropriate responses.
    Categories: faq, collab, personal, spam
    Return JSON: {"category": "...", "suggested_reply": "...", "priority": "high/medium/low"}"""
    
    prompt = f"Classify this Instagram DM and suggest a reply:\n\n{message}"
    
    result = call_openai(prompt, system_prompt)
    try:
        if "{" in result:
            start = result.index("{")
            end = result.rindex("}") + 1
            return json.loads(result[start:end])
    except:
        pass
    return {"category": "unknown", "suggested_reply": result, "priority": "medium"}


def generate_schedule(ideas: list, platforms: list, days: int = 7) -> list:
    """Generate a content schedule."""
    schedule = []
    start_date = datetime.now() + timedelta(days=1)
    
    for i, idea in enumerate(ideas[:days * 2]):
        for platform in platforms:
            post_date = start_date + timedelta(days=i // 2, hours=10 if i % 2 == 0 else 18)
            schedule.append({
                "date": post_date.strftime("%Y-%m-%d %H:%M"),
                "platform": platform,
                "content": idea.get("title", str(idea))[:100],
                "status": "scheduled"
            })
    
    return schedule


# Sidebar
with st.sidebar:
    st.image("https://raw.githubusercontent.com/microsoft/autogen/main/website/static/img/ag.svg", width=50)
    st.title("Navigation")
    
    page = st.radio(
        "Select Page",
        ["🏠 Dashboard", "🐦 Tweet Generator", "💡 Idea Finder", "📅 Scheduler", "🔬 Research", "💬 DM Classifier", "🤖 AI Chat"],
        label_visibility="collapsed"
    )
    
    st.divider()
    
    # API Status
    st.subheader("API Status")
    api_key = os.getenv("OPENAI_API_KEY", "")
    if api_key and api_key.startswith("sk-"):
        st.success("✅ OpenAI Connected")
    else:
        st.error("❌ OpenAI Not Configured")
    
    st.divider()
    st.caption("AutoGen Content Creator v1.0")


# Main content based on selected page
if page == "🏠 Dashboard":
    st.markdown('<p class="main-header">🤖 AutoGen Content Creator</p>', unsafe_allow_html=True)
    st.markdown('<p class="sub-header">AI-powered multi-agent system for content creation automation</p>', unsafe_allow_html=True)
    
    # Metrics
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.metric("Scheduled Posts", len(st.session_state.schedule), "+3")
    with col2:
        st.metric("Content Ideas", len(st.session_state.ideas), "+5")
    with col3:
        st.metric("Tweets Generated", "12", "+2")
    with col4:
        st.metric("Research Briefs", "3", "+1")
    
    st.divider()
    
    # Quick Actions
    st.subheader("⚡ Quick Actions")
    
    col1, col2, col3 = st.columns(3)
    
    with col1:
        if st.button("🎬 Promote Latest Video", use_container_width=True):
            st.session_state.quick_action = "promote"
            st.switch_page = "tweet"
    
    with col2:
        if st.button("💡 Find Content Ideas", use_container_width=True):
            st.session_state.quick_action = "ideas"
    
    with col3:
        if st.button("📅 View Schedule", use_container_width=True):
            st.session_state.quick_action = "schedule"
    
    st.divider()
    
    # Agent Status
    st.subheader("🤖 Agent Status")
    
    agents = [
        {"name": "YouTube-Twitter Agent", "status": "Ready", "icon": "🐦"},
        {"name": "Instagram DM Agent", "status": "Ready", "icon": "📸"},
        {"name": "Reddit Idea Agent", "status": "Ready", "icon": "🔴"},
        {"name": "Scheduler Agent", "status": "Ready", "icon": "📅"},
        {"name": "Research Crawler", "status": "Ready", "icon": "🔬"},
    ]
    
    cols = st.columns(len(agents))
    for i, agent in enumerate(agents):
        with cols[i]:
            st.markdown(f"""
            <div class="agent-card">
                <h4>{agent['icon']} {agent['name']}</h4>
                <p style="color: green;">● {agent['status']}</p>
            </div>
            """, unsafe_allow_html=True)


elif page == "🐦 Tweet Generator":
    st.header("🐦 Tweet Generator")
    st.write("Generate engaging tweets to promote your YouTube videos")
    
    with st.form("tweet_form"):
        video_title = st.text_input("Video Title", placeholder="Enter your video title...")
        video_url = st.text_input("Video URL", placeholder="https://youtube.com/watch?v=...")
        key_points = st.text_area("Key Points (optional)", placeholder="Main topics covered in the video...")
        
        submitted = st.form_submit_button("🚀 Generate Tweets", use_container_width=True)
        
        if submitted and video_title and video_url:
            with st.spinner("Generating tweet variations..."):
                tweets = generate_tweet_drafts(video_title, video_url, key_points)
                
            st.success("✅ Generated 3 tweet variations!")
            
            for i, tweet in enumerate(tweets, 1):
                st.markdown(f"**Tweet {i}** ({len(str(tweet))}/280 chars)")
                st.info(tweet)
                col1, col2 = st.columns([1, 4])
                with col1:
                    if st.button(f"📋 Copy", key=f"copy_{i}"):
                        st.toast("Copied to clipboard!")


elif page == "💡 Idea Finder":
    st.header("💡 Content Idea Finder")
    st.write("Discover trending content ideas for your niche")
    
    col1, col2 = st.columns([3, 1])
    
    with col1:
        topic = st.text_input("Enter your niche or topic", placeholder="e.g., AI tools for creators, Python tutorials...")
    
    with col2:
        count = st.number_input("Ideas count", min_value=5, max_value=20, value=10)
    
    if st.button("🔍 Find Ideas", use_container_width=True):
        if topic:
            with st.spinner("Discovering content ideas..."):
                ideas = find_content_ideas(topic, count)
                st.session_state.ideas = ideas
            
            st.success(f"✅ Found {len(ideas)} content ideas!")
    
    # Display ideas
    if st.session_state.ideas:
        st.divider()
        st.subheader("📝 Your Content Ideas")
        
        for i, idea in enumerate(st.session_state.ideas, 1):
            with st.expander(f"💡 {idea.get('title', f'Idea {i}')}", expanded=i<=3):
                st.markdown(f"**Angle:** {idea.get('angle', 'General')}")
                st.markdown("**Key Points:**")
                for point in idea.get('key_points', []):
                    st.markdown(f"- {point}")
                
                col1, col2 = st.columns(2)
                with col1:
                    if st.button("📅 Add to Schedule", key=f"sched_{i}"):
                        st.toast("Added to schedule!")
                with col2:
                    if st.button("🔬 Research This", key=f"research_{i}"):
                        st.session_state.research_topic = idea.get('title', '')


elif page == "📅 Scheduler":
    st.header("📅 Content Scheduler")
    st.write("Plan and manage your content calendar")
    
    # Generate Schedule
    with st.expander("➕ Generate New Schedule", expanded=not st.session_state.schedule):
        col1, col2 = st.columns(2)
        
        with col1:
            platforms = st.multiselect(
                "Platforms",
                ["Twitter", "Instagram", "LinkedIn", "TikTok"],
                default=["Twitter", "Instagram"]
            )
        
        with col2:
            days = st.slider("Days ahead", 7, 30, 14)
        
        if st.button("📅 Generate Schedule"):
            if st.session_state.ideas:
                schedule = generate_schedule(st.session_state.ideas, platforms, days)
                st.session_state.schedule = schedule
                st.success(f"✅ Generated schedule with {len(schedule)} posts!")
            else:
                st.warning("⚠️ No content ideas found. Generate ideas first!")
    
    # Display Schedule
    if st.session_state.schedule:
        st.divider()
        st.subheader("📆 Upcoming Posts")
        
        # Convert to dataframe for display
        import pandas as pd
        df = pd.DataFrame(st.session_state.schedule)
        
        # Color code by platform
        st.dataframe(
            df,
            use_container_width=True,
            hide_index=True,
            column_config={
                "date": st.column_config.DatetimeColumn("Date", format="MMM DD, YYYY HH:mm"),
                "platform": st.column_config.TextColumn("Platform"),
                "content": st.column_config.TextColumn("Content Preview"),
                "status": st.column_config.TextColumn("Status"),
            }
        )


elif page == "🔬 Research":
    st.header("🔬 Research Assistant")
    st.write("Get comprehensive research briefs for your content")
    
    topic = st.text_input(
        "Research Topic",
        value=st.session_state.get("research_topic", ""),
        placeholder="Enter a topic to research..."
    )
    
    if st.button("🔍 Start Research", use_container_width=True):
        if topic:
            with st.spinner("Conducting research..."):
                results = research_topic(topic)
                st.session_state.research_results = results
            
            st.success("✅ Research complete!")
    
    # Display results
    if st.session_state.research_results:
        st.divider()
        st.subheader(f"📚 Research: {st.session_state.research_results['topic']}")
        st.markdown(st.session_state.research_results['research'])
        
        # Export options
        col1, col2 = st.columns(2)
        with col1:
            st.download_button(
                "📥 Download as TXT",
                st.session_state.research_results['research'],
                file_name=f"research_{st.session_state.research_results['topic'][:20]}.txt"
            )


elif page == "💬 DM Classifier":
    st.header("💬 Instagram DM Classifier")
    st.write("Classify and generate replies for your Instagram DMs")
    
    dm_text = st.text_area(
        "Paste DM message",
        placeholder="Paste the Instagram DM message here...",
        height=150
    )
    
    if st.button("🏷️ Classify & Reply", use_container_width=True):
        if dm_text:
            with st.spinner("Analyzing message..."):
                result = classify_dm(dm_text)
            
            col1, col2 = st.columns(2)
            
            with col1:
                st.markdown("### Classification")
                category = result.get('category', 'unknown')
                priority = result.get('priority', 'medium')
                
                # Category badge
                category_colors = {
                    'faq': '🟢',
                    'collab': '🟡',
                    'personal': '🔵',
                    'spam': '🔴',
                    'unknown': '⚪'
                }
                
                st.markdown(f"**Category:** {category_colors.get(category, '⚪')} {category.upper()}")
                st.markdown(f"**Priority:** {priority.upper()}")
            
            with col2:
                st.markdown("### Suggested Reply")
                st.info(result.get('suggested_reply', 'No reply suggested'))
                
                if st.button("📋 Copy Reply"):
                    st.toast("Copied to clipboard!")


elif page == "🤖 AI Chat":
    st.header("🤖 AI Assistant Chat")
    st.write("Chat with your AI content assistant")
    
    # Quick prompt templates
    st.markdown("### ⚡ Quick Prompts")
    quick_cols = st.columns(4)
    
    quick_prompts = [
        ("🔥 Hook Ideas", "Generate 5 viral hook options for my content about [topic]. Make them punchy, curiosity-driven, and scroll-stopping."),
        ("📝 Content Script", "Write a short, sharp social media post. No generic intro, no fluff. Topic: [topic]"),
        ("🎥 Video Ideas", "Give me 5 content expansion ideas like '3 tactics everyone overlooks' or 'The silent killer of engagement'"),
        ("📌 CTA + Hashtags", "Generate 3 CTA variants and a hashtag set for content about [topic]"),
    ]
    
    for i, (label, prompt_template) in enumerate(quick_prompts):
        with quick_cols[i]:
            if st.button(label, key=f"quick_{i}", use_container_width=True):
                st.session_state.pending_prompt = prompt_template
    
    st.divider()
    
    # Chat interface
    for message in st.session_state.messages:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])
    
    # Handle pending prompt from quick buttons
    if "pending_prompt" in st.session_state and st.session_state.pending_prompt:
        prompt = st.session_state.pending_prompt
        st.session_state.pending_prompt = None
        st.session_state.messages.append({"role": "user", "content": prompt})
        st.rerun()
    
    # Chat input
    if prompt := st.chat_input("Ask anything about content creation..."):
        # Add user message
        st.session_state.messages.append({"role": "user", "content": prompt})
        with st.chat_message("user"):
            st.markdown(prompt)
        
        # Generate response
        with st.chat_message("assistant"):
            with st.spinner("🔥 Crafting your content..."):
                system_prompt = """You are an elite content strategist and viral content creator. Your style is:

🔥 HOOK OPTIONS (Always lead with attention-grabbing hooks):
- "The strategy no one told you about—until now."
- "This shift triples your results instantly."
- "You're losing growth because of this one mistake."

📝 PRIMARY CONTENT STYLE:
- Short, sharp insights
- No generic intro, no fluff
- Punchy, actionable, value-packed
- Use line breaks for readability
- Include emojis strategically

🏷 ALWAYS INCLUDE (when relevant):
- Hashtag sets like: #contentstrategy #creatorlife #aigrowth #socialmediahacks #growthblueprint
- Platform-specific hashtags

📌 CTA VARIANTS (end with engagement drivers):
- "Want the full breakdown? Tap follow."
- "Drop 'GO' and I'll send the advanced version."
- "Save this. You'll need it."
- "Share with a creator who needs this."

🎥 CONTENT EXPANSION IDEAS (suggest these when asked):
- "3 tactics everyone overlooks"
- "The silent killer of engagement"  
- "How pros plan a weekly pipeline"
- "What 1M+ creators do differently"
- "The algorithm hack no one talks about"

EXPERTISE AREAS:
- YouTube video strategy & thumbnails
- Instagram/TikTok viral hooks
- Twitter/X thread mastery
- Content repurposing systems
- Audience psychology & engagement
- SEO and discoverability
- Monetization strategies

Always be specific, actionable, and results-focused. No generic advice."""
                
                response = call_openai(prompt, system_prompt)
                st.markdown(response)
        
        st.session_state.messages.append({"role": "assistant", "content": response})
    
    # Clear chat button
    if st.session_state.messages:
        if st.button("🗑️ Clear Chat"):
            st.session_state.messages = []
            st.rerun()


# Footer
st.divider()
st.caption("Built with ❤️ using AutoGen & Streamlit | © 2024 Content Creator AI")
