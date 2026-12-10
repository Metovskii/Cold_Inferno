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

private:
	float BobTime = 0.0f;
	float MessageTime = -100.0f;
};
