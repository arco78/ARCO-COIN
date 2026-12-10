import React from 'react';
import { Check, Lock, Sparkles } from 'lucide-react';
import { formatCompactNumber } from '../data/gameData';
import { CoinSkin, CoinSkinId, Language } from '../types/game';
import { CoinArtwork } from './WinterCoin';

interface CoinSkinStudioProps {
  lang: Language;
  skins: CoinSkin[];
  tokenSymbol: string;
  balance: number;
  activeSkinId: CoinSkinId;
  unlockedSkins: CoinSkinId[];
  onSelectOrBuySkin: (skin: CoinSkin) => void;
  compact?: boolean;
}

export const CoinSkinStudio: React.FC<CoinSkinStudioProps> = ({
  lang,
  skins,
  tokenSymbol,
  balance,
  activeSkinId,
  unlockedSkins,
  onSelectOrBuySkin,
  compact = false,
}) => {
  return (
    <div className={compact ? 'grid grid-cols-2 sm:grid-cols-3 gap-3' : 'grid grid-cols-1 sm:grid-cols-2 gap-3.5'}>
      {skins.map((skin) => {
        const isUnlocked = unlockedSkins.includes(skin.id);
        const isActive = activeSkinId === skin.id;
        const canAfford = balance >= skin.price;

        return (
          <div
            key={skin.id}
            className={`group relative rounded-[24px] p-3.5 transition-transform duration-200 ${
              isActive
                ? 'liquid-glass ring-1 ring-white/45 shadow-[0_0_28px_rgba(125,211,252,0.22)]'
                : 'liquid-glass-subtle hover:bg-white/[0.08]'
            }`}
          >
            <div className="flex items-center gap-3">
              <div className="shrink-0 relative flex items-center justify-center">
                <CoinArtwork
                  skin={skin}
                  size={compact ? 64 : 76}
                  showIcicles={false}
                  className="drop-shadow-[0_6px_14px_rgba(0,0,0,0.45)] transition-transform duration-200 group-hover:scale-105"
                />
              </div>

              <div className="min-w-0 flex-1">
                <div className="text-[11px] font-medium text-sky-200/90 truncate">
                  {lang === 'uz' ? skin.rarityUz : skin.rarityEn}
                  {skin.bonusTap > 0 && (
                    <>
                      <span className="mx-1.5 text-white/35">·</span>
                      <span className="font-num text-amber-200">+{skin.bonusTap}/tap</span>
                    </>
                  )}
                </div>

                <h4 className="font-display font-bold text-sm sm:text-base text-white truncate mt-0.5">
                  {lang === 'uz' ? skin.nameUz : skin.nameEn}
                </h4>

                <p className="text-xs text-slate-300/80 line-clamp-1 mt-0.5">
                  {lang === 'uz' ? skin.subtitleUz : skin.subtitleEn}
                </p>

                {skin.bonusPerHour > 0 && (
                  <div className="text-[11px] font-num text-emerald-300 mt-1">
                    +{formatCompactNumber(skin.bonusPerHour)} / {lang === 'uz' ? 'soat' : 'hr'}
                  </div>
                )}
              </div>
            </div>

            <div className="mt-3 pt-2.5 border-t border-white/15 flex items-center justify-between gap-2">
              {isActive ? (
                <span className="inline-flex items-center gap-1.5 text-xs font-semibold text-sky-200">
                  <Check className="w-4 h-4" />
                  {lang === 'uz' ? 'Tanlangan' : 'Equipped'}
                </span>
              ) : isUnlocked ? (
                <button
                  type="button"
                  onClick={() => onSelectOrBuySkin(skin)}
                  className="w-full min-h-[38px] px-3 py-1.5 rounded-full text-xs font-semibold liquid-glass-pill text-white hover:brightness-110 transition-all cursor-pointer whitespace-nowrap"
                >
                  {lang === 'uz' ? 'Tangaga qo‘yish' : 'Equip Skin'}
                </button>
              ) : (
                <button
                  type="button"
                  onClick={() => onSelectOrBuySkin(skin)}
                  disabled={!canAfford}
                  className={`w-full min-h-[38px] px-3 py-1.5 rounded-full text-xs font-semibold flex items-center justify-center gap-1.5 transition-all whitespace-nowrap ${
                    canAfford
                      ? 'bg-gradient-to-r from-amber-300/90 to-rose-400/90 hover:brightness-110 text-slate-950 font-bold shadow-sm cursor-pointer'
                      : 'bg-white/[0.04] text-slate-300/60 border border-white/15 cursor-not-allowed'
                  }`}
                >
                  {canAfford ? <Sparkles className="w-3.5 h-3.5" /> : <Lock className="w-3.5 h-3.5" />}
                  <span className="font-num">
                    {formatCompactNumber(skin.price)} {tokenSymbol}
                  </span>
                </button>
              )}
            </div>
          </div>
        );
      })}
    </div>
  );
};
