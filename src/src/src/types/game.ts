export type Language = 'uz' | 'en';

export type TabId = 'mine' | 'boost' | 'earn' | 'friends' | 'shop';

export type CoinSkinId = string;

export interface CoinSkin {
  id: CoinSkinId;
  nameUz: string;
  nameEn: string;
  subtitleUz: string;
  subtitleEn: string;
  rarityUz: string;
  rarityEn: string;
  price: number;
  bonusTap: number;
  bonusPerHour: number;
  outerRimStart: string;
  outerRimMid: string;
  outerRimEnd: string;
  innerRingGlow: string;
  faceBgStart: string;
  faceBgEnd: string;
  emblemPrimary: string;
  emblemSecondary: string;
  emblemHighlight: string;
  accentOrnament: string;
  icicleTint: string;
  snowflakeColor: string;
  auraColor: string;
  tapTextColor: string;
  ornamentStyle: 'holly' | 'crystal' | 'aurora' | 'wreath' | 'geometric' | 'crown';
}

export interface UpgradeItem {
  id: string;
  category: 'tap' | 'passive';
  nameUz: string;
  nameEn: string;
  descUz: string;
  descEn: string;
  baseCost: number;
  costMultiplier: number;
  effectPerLevel: number;
  maxLevel: number;
  iconKey: 'pickaxe' | 'gloves' | 'crystal' | 'turbine' | 'cabin' | 'aurora';
}

export interface TierPack {
  id: string;
  tierLabel: string;
  nameUz: string;
  nameEn: string;
  cost: number;
  rewardPerHour: number;
  rewardTap: number;
  badgeIcon: 'gift' | 'ribbon-red' | 'ribbon-gold' | 'crown' | 'trophy';
  accentClass: string;
  isContest?: boolean;
}

export interface QuestItem {
  id: string;
  titleUz: string;
  titleEn: string;
  descUz: string;
  descEn: string;
  reward: number;
  type: 'daily' | 'winter' | 'social' | 'story-tg' | 'story-ig' | 'mandatory';
  targetTaps?: number;
  linkUrl?: string;
}

export interface FriendRecord {
  id: string;
  username: string;
  tierUz: string;
  tierEn: string;
  level: 1 | 2;
  earnedForYou: number;
}

export interface LeaderboardEntry {
  rank: number;
  username: string;
  skinId: CoinSkinId;
  score: number;
  isUser?: boolean;
}

export interface FloatingTap {
  id: number;
  x: number;
  y: number;
  amount: number;
  isTurbo: boolean;
}

export interface OwnerEditableConfig {
  brandName: string;
  tokenSymbol: string;
  username: string;
  seasonTitleUz: string;
  seasonTitleEn: string;
  contestTitleUz: string;
  contestTitleEn: string;
  contestSubtitleUz: string;
  contestSubtitleEn: string;
  mandatoryChannel: string;
  mandatorySubEnforced: boolean;
  mandatorySubReward: number;
  tgStoryReward: number;
  igStoryReward: number;
  referralLv1Pct: number;
  referralLv2Pct: number;
  turboMultiplier: number;
  turboDurationSec: number;
  snowEnabled: boolean;
  glassTransparency: number;
  skins: CoinSkin[];
  packs: TierPack[];
  quests: QuestItem[];
  leaderboard: LeaderboardEntry[];
  ownerPinHash: string | null;
}

export interface PersistedGameState {
  balance: number;
  totalEarned: number;
  totalTaps: number;
  playTimeSeconds: number;
  energy: number;
  maxEnergy: number;
  energyRegenPerSec: number;
  baseTapPower: number;
  baseProfitPerHour: number;
  activeSkinId: CoinSkinId;
  unlockedSkins: CoinSkinId[];
  upgradeLevels: Record<string, number>;
  purchasedPacks: string[];
  completedQuests: string[];
  mandatorySubVerified: boolean;
  turboCharges: number;
  fullEnergyCharges: number;
  language: Language;
  soundEnabled: boolean;
  lastSavedAt: number;
  ownerConfig: OwnerEditableConfig;
  }
