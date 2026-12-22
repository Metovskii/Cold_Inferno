#pragma once

#include "CoreMinimal.h"
#include "UI/CIWidgetBase.h"
#include "CIHUDWidget.generated.h"

class UBorder;
class UImage;
class UTextBlock;
class UTexture2D;
class UCanvasPanelSlot;
class UProgressBar;

/** In-game HUD: first-person weapon sprite with bob, crosshair, health, armour, ammo, weapon slots, messages. */
UCLASS()
class DOOMLIKE_API UCIHUDWidget : public UCIWidgetBase
{
	GENERATED_BODY()

public:
	void ShowMessage(const FText& Message);
	void ShowDeath();
	/** Interaction hint under the crosshair; empty text hides it. */
	void SetPrompt(const FText& Prompt);
	void SetKeys(bool bRed, bool bBlue);
	void ShowHitMarker(bool bKill);
	void ShowHeadshot();
	/** A control hint in a small panel at the left edge, for a few seconds. */
	void ShowHint(const FText& Hint);
	float HeadshotTime = -10.0f;
	/** RelativeYaw: 0 = attacker ahead, 90 = right, -90 = left, 180 = behind. */
	void ShowDamageDirection(float RelativeYaw);

protected:
	virtual void BuildWidget(UCanvasPanel* Root) override;
	virtual void NativeTick(const FGeometry& MyGeometry, float InDeltaTime) override;

	UPROPERTY(Transient)
	TObjectPtr<UBorder> DamageFlash;

	UPROPERTY(Transient)
	TObjectPtr<UImage> WeaponImage;

	UPROPERTY(Transient)
	TObjectPtr<UCanvasPanelSlot> WeaponSlot;

	UPROPERTY(Transient)
	TObjectPtr<UImage> Crosshair;

	UPROPERTY(Transient)
	TObjectPtr<UTextBlock> HealthText;

	UPROPERTY(Transient)
	TObjectPtr<UTextBlock> ArmorText;

	UPROPERTY(Transient)
	TObjectPtr<UTextBlock> AmmoText;

	UPROPERTY(Transient)
	TObjectPtr<UTextBlock> WeaponNameText;

	UPROPERTY(Transient)
	TArray<TObjectPtr<UTextBlock>> SlotTexts;

	UPROPERTY(Transient)
	TObjectPtr<UTextBlock> MessageText;

	/** "GIZLI 1 / 3" in the top right corner. */
	UPROPERTY(Transient)
	TObjectPtr<UTextBlock> SecretText;

	UPROPERTY(Transient)
	TObjectPtr<UTextBlock> FpsText;

	UPROPERTY(Transient)
	TObjectPtr<class UWidget> HintPanel;

	UPROPERTY(Transient)
	TObjectPtr<UTextBlock> HintText;

	float HintTime = -100.0f;

	int32 FpsFrames = 0;
	float FpsTime = 0.0f;

	/** Chapter card shown for a few seconds when a chapter begins: name and its three goals. */
	UPROPERTY(Transient)
	TObjectPtr<class UWidget> ChapterCard;

	UPROPERTY(Transient)
	TObjectPtr<UTextBlock> ChapterTitle;

	UPROPERTY(Transient)
	TArray<TObjectPtr<UTextBlock>> GoalTexts;

	double ShownChapterStart = -1.0;
	float ChapterCardTime = -100.0f;

	UPROPERTY(Transient)
	TObjectPtr<UTextBlock> DeathText;

	UPROPERTY(Transient)
	TObjectPtr<UTexture2D> ShownWeaponTex;

	UPROPERTY(Transient)
	TObjectPtr<UTextBlock> PromptText;

	UPROPERTY(Transient)
	TObjectPtr<UTextBlock> BossNameText;

	UPROPERTY(Transient)
	TObjectPtr<UProgressBar> BossBar;

	UPROPERTY(Transient)
	TObjectPtr<UImage> RedKeyIcon;

	UPROPERTY(Transient)
	TObjectPtr<UImage> BlueKeyIcon;

	UPROPERTY(Transient)
	TObjectPtr<UTextBlock> HitMarker;

	UPROPERTY(Transient)
	TArray<TObjectPtr<UImage>> AbilityIcons;

	UPROPERTY(Transient)
	TArray<TObjectPtr<UTextBlock>> AbilityTexts;

	/** Front, right, back, left. */
	UPROPERTY(Transient)
	TArray<TObjectPtr<UBorder>> DamageEdges;

private:
	float BobTime = 0.0f;
	float MessageTime = -100.0f;
	float HitMarkerTime = -100.0f;
	bool bHitMarkerKill = false;
	float EdgeTimes[4] = { -100.0f, -100.0f, -100.0f, -100.0f };
};
