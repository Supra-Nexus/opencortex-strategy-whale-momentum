"""
Momentum-based trading strategy implementation.

Copyright (c) 2025-2026 Supra Nexus
Proprietary and Confidential
"""

import asyncio
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional
from enum import Enum
import json


class SignalType(str, Enum):
    """Type of signal that triggered the strategy."""
    WHALE_BUY = "whale_buy"
    WHALE_ACCUMULATION = "whale_accumulation"
    INFLUENCER_POST = "influencer_post"
    SOCIAL_VELOCITY_SPIKE = "social_velocity_spike"
    VOLUME_SPIKE = "volume_spike"
    PRICE_MOMENTUM = "price_momentum"
    COMBINED_SIGNAL = "combined_signal"


class UrgencyLevel(str, Enum):
    """Strategy execution priority levels."""
    URGENT = "urgent"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


@dataclass
class WhaleSignal:
    """Represents a detected whale transaction signal."""
    token_symbol: str
    transaction_type: str  # "buy", "sell", "transfer"
    amount_usd: float
    wallet_address: str
    wallet_type: str  # "known_whale", "smart_money", "exchange", "unknown"
    impact_score: float  # 0-1 scale
    timestamp: datetime
    exchange: Optional[str] = None
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "token_symbol": self.token_symbol,
            "transaction_type": self.transaction_type,
            "amount_usd": self.amount_usd,
            "wallet_address": self.wallet_address,
            "wallet_type": self.wallet_type,
            "impact_score": self.impact_score,
            "timestamp": self.timestamp.isoformat(),
            "exchange": self.exchange
        }


@dataclass
class InfluencerSignal:
    """Social media signal data."""
    influencer_name: str
    influencer_tier: int
    post_content: str
    mentioned_tokens: List[str]
    sentiment: str  # "bullish", "bearish", "neutral"
    confidence: float  # 0-1 scale
    engagement_score: float  # likes + retweets + views (normalized)
    viral_potential: float  # 0-1 scale
    timestamp: datetime
    post_url: Optional[str] = None
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "influencer_name": self.influencer_name,
            "influencer_tier": self.influencer_tier,
            "post_content": self.post_content,
            "mentioned_tokens": self.mentioned_tokens,
            "sentiment": self.sentiment,
            "confidence": self.confidence,
            "engagement_score": self.engagement_score,
            "viral_potential": self.viral_potential,
            "timestamp": self.timestamp.isoformat(),
            "post_url": self.post_url
        }


@dataclass
class MomentumSignal:
    """Represents a momentum opportunity signal."""
    token_symbol: str
    signal_type: SignalType
    urgency_level: UrgencyLevel
    confidence_score: float  # 0-1 scale (combined from all signals)
    
    # Price & Volume
    price_change_5m: Optional[float] = None
    price_change_1h: Optional[float] = None
    volume_spike_multiplier: Optional[float] = None  # e.g., 5x average
    
    # Social Signals
    tweet_velocity_spike: Optional[float] = None  # e.g., 3.5x baseline
    influencer_signals: List[InfluencerSignal] = field(default_factory=list)
    
    # Whale Signals
    whale_signals: List[WhaleSignal] = field(default_factory=list)
    net_whale_flow_usd: Optional[float] = None  # Net buying (+) or selling (-)
    
    # Combined Score
    smart_money_score: float = 0.0  # 0-1 (whale activity)
    social_score: float = 0.0       # 0-1 (influencer + velocity)
    onchain_score: float = 0.0      # 0-1 (holder growth, tx volume)
    technical_score: float = 0.0    # 0-1 (price momentum, RSI)
    
    # Metadata
    detected_at: datetime = field(default_factory=datetime.utcnow)
    expires_at: Optional[datetime] = None
    
    def calculate_total_confidence(self) -> float:
        """Calculate weighted confidence score."""
        return (
            self.smart_money_score * 0.40 +
            self.social_score * 0.25 +
            self.onchain_score * 0.25 +
            self.technical_score * 0.10
        )
    
    def determine_urgency(self) -> UrgencyLevel:
        """Determine execution priority based on signal characteristics."""
        # Check whale signals
        high_impact_whales = sum(1 for w in self.whale_signals if w.impact_score >= 0.7)
        
        # Check influencer signals
        tier1_influencers = sum(1 for i in self.influencer_signals if i.influencer_tier == 1)
        tier2_influencers = sum(1 for i in self.influencer_signals if i.influencer_tier == 2)
        
        # URGENT conditions
        if (
            high_impact_whales >= 3 or
            tier1_influencers >= 1 or
            (self.tweet_velocity_spike and self.tweet_velocity_spike >= 5.0) or
            (self.volume_spike_multiplier and self.volume_spike_multiplier >= 10.0)
        ):
            return UrgencyLevel.URGENT
        
        # HIGH conditions
        if (
            high_impact_whales >= 2 or
            tier2_influencers >= 1 or
            (self.tweet_velocity_spike and self.tweet_velocity_spike >= 3.0) or
            (self.volume_spike_multiplier and self.volume_spike_multiplier >= 5.0)
        ):
            return UrgencyLevel.HIGH
        
        # MEDIUM conditions
        if (
            high_impact_whales >= 1 or
            len(self.influencer_signals) >= 1 or
            (self.tweet_velocity_spike and self.tweet_velocity_spike >= 2.0)
        ):
            return UrgencyLevel.MEDIUM
        
        return UrgencyLevel.LOW
    
    def should_fast_track(self) -> bool:
        """Check if signal meets fast-track criteria."""
        signal_types = set()
        if self.whale_signals:
            signal_types.add("whale")
        if self.influencer_signals:
            signal_types.add("influencer")
        if self.tweet_velocity_spike and self.tweet_velocity_spike >= 2.0:
            signal_types.add("social_velocity")
        if self.price_change_5m and abs(self.price_change_5m) >= 5.0:
            signal_types.add("price_momentum")
        
        return (
            self.urgency_level == UrgencyLevel.URGENT and
            self.calculate_total_confidence() >= 0.75 and
            len(signal_types) >= 2
        )
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "token_symbol": self.token_symbol,
            "signal_type": self.signal_type.value,
            "urgency_level": self.urgency_level.value,
            "confidence_score": self.confidence_score,
            "price_change_5m": self.price_change_5m,
            "price_change_1h": self.price_change_1h,
            "volume_spike_multiplier": self.volume_spike_multiplier,
            "tweet_velocity_spike": self.tweet_velocity_spike,
            "influencer_signals": [i.to_dict() for i in self.influencer_signals],
            "whale_signals": [w.to_dict() for w in self.whale_signals],
            "net_whale_flow_usd": self.net_whale_flow_usd,
            "smart_money_score": self.smart_money_score,
            "social_score": self.social_score,
            "onchain_score": self.onchain_score,
            "technical_score": self.technical_score,
            "total_confidence": self.calculate_total_confidence(),
            "detected_at": self.detected_at.isoformat(),
            "expires_at": self.expires_at.isoformat() if self.expires_at else None,
            "should_fast_track": self.should_fast_track()
        }


class WhaleMomentumDetector:
    """
    Detects whale-triggered momentum opportunities across all tokens.
    
    Integrates:
    - X Intelligence (tweet velocity, influencer posts)
    - OnChain Analytics (whale transactions, smart money)
    - Market Scanner (price momentum, volume spikes)
    """
    
    def __init__(
        self,
        x_intelligence_agent=None,
        onchain_agent=None,
        influencer_agent=None,
        market_scanner=None
    ):
        """Initialize the momentum detector."""
        self.x_intelligence = x_intelligence_agent
        self.onchain_agent = onchain_agent
        self.influencer_agent = influencer_agent
        self.market_scanner = market_scanner
        
        # Active signals (token -> MomentumSignal)
        self.active_signals: Dict[str, MomentumSignal] = {}
        
        # Signal history for deduplication
        self.signal_history: List[Dict[str, Any]] = []
        self.max_history = 1000
    
    async def scan_all_tokens(self, token_list: Optional[List[str]] = None) -> List[MomentumSignal]:
        """
        Scan all available tokens for momentum opportunities.
        
        Args:
            token_list: Optional list of tokens to scan. If None, scans top 150 tokens.
            
        Returns:
            List of detected momentum signals
        """
        if token_list is None:
            # Default token list (top 150 by market cap)
            token_list = await self._get_top_tokens(limit=150)
        
        signals = []
        
        # Parallel scanning for performance
        tasks = [self._analyze_token(token) for token in token_list]
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        for result in results:
            if isinstance(result, MomentumSignal):
                signals.append(result)
            elif isinstance(result, Exception):
                # Log error but continue
                print(f"Error analyzing token: {result}")
        
        return signals
    
    async def _analyze_token(self, token_symbol: str) -> Optional[MomentumSignal]:
        """
        Analyze a single token for momentum signals.
        
        Combines:
        1. Whale signals from OnChain Analytics
        2. Influencer mentions from Influencer Tracking
        3. Social velocity from X Intelligence
        4. Price/volume from Market Scanner
        """
        signal = MomentumSignal(
            token_symbol=token_symbol,
            signal_type=SignalType.COMBINED_SIGNAL,
            urgency_level=UrgencyLevel.LOW,
            confidence_score=0.0
        )
        
        # 1. Get whale signals
        if self.onchain_agent:
            whale_data = await self._get_whale_signals(token_symbol)
            signal.whale_signals = whale_data.get("whale_signals", [])
            signal.net_whale_flow_usd = whale_data.get("net_flow", 0.0)
            signal.smart_money_score = whale_data.get("score", 0.0)
        
        # 2. Get influencer signals
        if self.influencer_agent:
            influencer_data = await self._get_influencer_signals(token_symbol)
            signal.influencer_signals = influencer_data.get("influencer_signals", [])
            signal.social_score = influencer_data.get("score", 0.0)
        
        # 3. Get social velocity
        if self.x_intelligence:
            velocity_data = await self._get_social_velocity(token_symbol)
            signal.tweet_velocity_spike = velocity_data.get("spike_magnitude", 0.0)
            # Update social score if velocity is significant
            if signal.tweet_velocity_spike >= 2.0:
                signal.social_score = max(signal.social_score, velocity_data.get("score", 0.0))
        
        # 4. Get price/volume data
        if self.market_scanner:
            market_data = await self._get_market_data(token_symbol)
            signal.price_change_5m = market_data.get("price_change_5m", 0.0)
            signal.price_change_1h = market_data.get("price_change_1h", 0.0)
            signal.volume_spike_multiplier = market_data.get("volume_spike", 1.0)
            signal.technical_score = market_data.get("score", 0.0)
        
        # Calculate total confidence and urgency
        signal.confidence_score = signal.calculate_total_confidence()
        signal.urgency_level = signal.determine_urgency()
        
        # Set expiration (urgent signals expire in 5 minutes)
        if signal.urgency_level == UrgencyLevel.URGENT:
            signal.expires_at = datetime.utcnow() + timedelta(minutes=5)
        elif signal.urgency_level == UrgencyLevel.HIGH:
            signal.expires_at = datetime.utcnow() + timedelta(minutes=15)
        else:
            signal.expires_at = datetime.utcnow() + timedelta(hours=1)
        
        # Only return if confidence is above threshold
        if signal.confidence_score >= 0.50:
            return signal
        
        return None
    
    async def _get_whale_signals(self, token_symbol: str) -> Dict[str, Any]:
        """Get whale signals from OnChain Analytics Agent."""
        # TODO: Integrate with actual OnChain Analytics Agent
        # For now, return mock structure
        return {
            "whale_signals": [],
            "net_flow": 0.0,
            "score": 0.0
        }
    
    async def _get_influencer_signals(self, token_symbol: str) -> Dict[str, Any]:
        """Get influencer signals from Influencer Tracking Agent."""
        # TODO: Integrate with actual Influencer Tracking Agent
        return {
            "influencer_signals": [],
            "score": 0.0
        }
    
    async def _get_social_velocity(self, token_symbol: str) -> Dict[str, Any]:
        """Get social velocity from X Intelligence."""
        # TODO: Integrate with actual X Intelligence module
        return {
            "spike_magnitude": 1.0,
            "score": 0.0
        }
    
    async def _get_market_data(self, token_symbol: str) -> Dict[str, Any]:
        """Get market data from Market Scanner."""
        # TODO: Integrate with actual Market Scanner
        return {
            "price_change_5m": 0.0,
            "price_change_1h": 0.0,
            "volume_spike": 1.0,
            "score": 0.0
        }
    
    async def _get_top_tokens(self, limit: int = 150) -> List[str]:
        """Get top tokens by market cap."""
        # TODO: Integrate with actual market data source
        # For now, return common tokens
        return [
            "BTC/USDT", "ETH/USDT", "SOL/USDT", "BNB/USDT", "XRP/USDT",
            "ADA/USDT", "DOGE/USDT", "AVAX/USDT", "DOT/USDT", "MATIC/USDT",
            "LINK/USDT", "UNI/USDT", "ATOM/USDT", "LTC/USDT", "ETC/USDT"
        ][:limit]


class FastTrackOrchestrator:
    """
    Fast-track orchestrator for whale-triggered momentum strategies.
    
    Key features:
    - Skips testing for URGENT signals
    - Expedited agent consensus (30s timeout instead of 120s)
    - Priority queue routing (priority 0 for URGENT)
    - Immediate execution upon approval
    """
    
    def __init__(self, strategy_orchestrator=None, agent_swarm=None):
        """Initialize the fast-track orchestrator."""
        self.orchestrator = strategy_orchestrator
        self.agent_swarm = agent_swarm
        
        # Tracking
        self.fast_tracked_count = 0
        self.success_count = 0
        self.rejection_count = 0
    
    async def process_momentum_signal(
        self,
        signal: MomentumSignal,
        skip_testing: bool = None
    ) -> Dict[str, Any]:
        """
        Process a momentum signal and generate strategy.
        
        Args:
            signal: The momentum signal to process
            skip_testing: If True, skip backtesting. If None, auto-determine based on signal.
            
        Returns:
            Dict with strategy generation results
        """
        # Auto-determine if we should skip testing
        if skip_testing is None:
            skip_testing = signal.should_fast_track()
        
        # Determine priority for queue
        priority_map = {
            UrgencyLevel.URGENT: 0,
            UrgencyLevel.HIGH: 1,
            UrgencyLevel.MEDIUM: 2,
            UrgencyLevel.LOW: 3
        }
        priority = priority_map.get(signal.urgency_level, 3)
        
        # Determine consensus timeout
        consensus_timeout = 30 if signal.urgency_level == UrgencyLevel.URGENT else 120
        
        # Create strategy parameters
        strategy_params = self._create_strategy_params(signal)
        
        # Generate strategy with fast-track options
        result = await self._generate_strategy(
            signal=signal,
            params=strategy_params,
            priority=priority,
            skip_testing=skip_testing,
            consensus_timeout=consensus_timeout
        )
        
        # Track results
        if result.get("approved"):
            self.success_count += 1
        else:
            self.rejection_count += 1
        
        if skip_testing:
            self.fast_tracked_count += 1
        
        return result
    
    def _create_strategy_params(self, signal: MomentumSignal) -> Dict[str, Any]:
        """
        Create strategy parameters based on momentum signal.
        
        Risk management based on manifest tiers:
        - Tier 1 (5x+ spike OR 3+ whales): 5% max position, -50% stop
        - Tier 2 (2-5x spike OR consistent whales): 10% max, -30% stop
        - Tier 3 (<2x spike, established): 20% max, -15% stop
        """
        # Determine tier
        velocity = signal.tweet_velocity_spike or 1.0
        whale_count = len([w for w in signal.whale_signals if w.impact_score >= 0.7])
        
        if velocity >= 5.0 or whale_count >= 3:
            tier = 1
            position_size = 0.05  # 5%
            stop_loss = 0.50      # 50%
            take_profit = 2.0     # 200% (10x target)
        elif velocity >= 2.0 or whale_count >= 1:
            tier = 2
            position_size = 0.10  # 10%
            stop_loss = 0.30      # 30%
            take_profit = 1.0     # 100% (5x target)
        else:
            tier = 3
            position_size = 0.20  # 20%
            stop_loss = 0.15      # 15%
            take_profit = 0.50    # 50% (2x target)
        
        return {
            "token_symbol": signal.token_symbol,
            "tier": tier,
            "position_size_pct": position_size * 100,
            "stop_loss_pct": stop_loss * 100,
            "take_profit_pct": take_profit * 100,
            "max_duration_hours": 48 if tier == 1 else 24,
            "confidence": signal.confidence_score,
            "signal_types": self._get_signal_types(signal),
            "whale_count": whale_count,
            "velocity_spike": velocity,
            "reasoning": self._generate_reasoning(signal)
        }
    
    def _get_signal_types(self, signal: MomentumSignal) -> List[str]:
        """Extract signal types present."""
        types = []
        if signal.whale_signals:
            types.append("whale_activity")
        if signal.influencer_signals:
            types.append("influencer_mention")
        if signal.tweet_velocity_spike and signal.tweet_velocity_spike >= 2.0:
            types.append("social_velocity")
        if signal.price_change_5m and abs(signal.price_change_5m) >= 5.0:
            types.append("price_momentum")
        return types
    
    def _generate_reasoning(self, signal: MomentumSignal) -> str:
        """Generate human-readable reasoning for the strategy."""
        parts = []
        
        if signal.whale_signals:
            whale_count = len(signal.whale_signals)
            net_flow = signal.net_whale_flow_usd or 0
            parts.append(f"{whale_count} whale signal(s) detected with ${net_flow:,.0f} net flow")
        
        if signal.influencer_signals:
            tier1 = sum(1 for i in signal.influencer_signals if i.influencer_tier == 1)
            tier2 = sum(1 for i in signal.influencer_signals if i.influencer_tier == 2)
            if tier1 > 0:
                parts.append(f"{tier1} Tier 1 influencer mention(s)")
            if tier2 > 0:
                parts.append(f"{tier2} Tier 2 influencer mention(s)")
        
        if signal.tweet_velocity_spike and signal.tweet_velocity_spike >= 2.0:
            parts.append(f"{signal.tweet_velocity_spike:.1f}x social velocity spike")
        
        if signal.price_change_5m:
            parts.append(f"{signal.price_change_5m:+.1f}% price move in 5 minutes")
        
        reasoning = ". ".join(parts) + f". Total confidence: {signal.confidence_score:.1%}"
        return reasoning
    
    async def _generate_strategy(
        self,
        signal: MomentumSignal,
        params: Dict[str, Any],
        priority: int,
        skip_testing: bool,
        consensus_timeout: int
    ) -> Dict[str, Any]:
        """Generate strategy with fast-track options."""
        # TODO: Integrate with actual strategy orchestrator
        # For now, return mock result
        return {
            "approved": True,
            "strategy_id": f"whale_momentum_{signal.token_symbol}_{int(datetime.utcnow().timestamp())}",
            "priority": priority,
            "skip_testing": skip_testing,
            "consensus_timeout": consensus_timeout,
            "params": params,
            "fast_tracked": skip_testing,
            "generated_at": datetime.utcnow().isoformat()
        }
    
    def get_stats(self) -> Dict[str, Any]:
        """Get orchestrator statistics."""
        return {
            "fast_tracked_count": self.fast_tracked_count,
            "success_count": self.success_count,
            "rejection_count": self.rejection_count,
            "success_rate": self.success_count / max(1, self.success_count + self.rejection_count)
        }
