#pragma once

#include "CoreMinimal.h"
#include "UI/CIWidgetBase.h"
#include "CIMainMenuWidget.generated.h"

class UVerticalBox;
class UCISettingsWidget;

/** Title screen: logo over the cathedral background, New Game / Settings / Quit. */
UCLASS()
class DOOMLIKE_API UCIMainMenuWidget : public UCIWidgetBase
{
	GENERATED_BODY()

public:
	/** Level opened by "Yeni Oyun". */
	FString GameMap = TEXT("/Game/ColdInferno/Maps/MAP_Arena");

protected:
	virtual void BuildWidget(UCanvasPanel* Root) override;
	virtual void NativeOnInitialized() override;
	virtual void NativeTick(const FGeometry& MyGeometry, float InDeltaTime) override;

	UFUNCTION() void OnNewGameClicked();
	UFUNCTION() void OnSettingsClicked();
	UFUNCTION() void OnQuitClicked();
	UFUNCTION() void OnDifficultyClicked();
	UFUNCTION() void OnLanguageClicked();
	UFUNCTION() void OnContinueClicked();
	void OnSlotsClosed();

	void OnSettingsClosed();
	void RefreshDifficulty();

	UPROPERTY(Transient)
	TObjectPtr<UVerticalBox> Buttons;

	UPROPERTY(Transient)
	TObjectPtr<class UTextBlock> DifficultyLabel;

	UPROPERTY(Transient)
	TObjectPtr<class UTextBlock> DifficultyHint;

	UPROPERTY(Transient)
	TObjectPtr<UCISettingsWidget> Settings;

	UPROPERTY(Transient)
	TObjectPtr<class UCISlotsWidget> SlotsScreen;

	UPROPERTY(Transient)
	TObjectPtr<class UTextBlock> LanguageLabel;

	UPROPERTY(Transient)
	TObjectPtr<class UTextBlock> ContinueLabel;

	/** Animated title scene: layers that drift with the mouse, twinkling stars, snow, flickering windows. */
	struct FLayer
	{
		TObjectPtr<class UImage> Image;
		float Parallax = 0.0f;
		float Drift = 0.0f;
	};
	TArray<FLayer> Layers;

	UPROPERTY(Transient)
	TArray<TObjectPtr<class UImage>> Stars;

	UPROPERTY(Transient)
	TArray<TObjectPtr<class UImage>> Flakes;

	UPROPERTY(Transient)
	TObjectPtr<class UImage> WindowsLayer;

	UPROPERTY(Transient)
	TObjectPtr<class UImage> AuroraLayer;

	UPROPERTY(Transient)
	TObjectPtr<class UImage> MoonImage;

	UPROPERTY(Transient)
	TObjectPtr<class UImage> LogoImage;

	UPROPERTY(Transient)
	TObjectPtr<class UBorder> FadeIn;

	UPROPERTY(Transient)
	TObjectPtr<class UWidget> BoardPanel;

	UPROPERTY(Transient)
	TObjectPtr<class UTextBlock> PressHint;

	TArray<FVector2D> StarPos;
	TArray<FVector4> FlakeState;  // x, y (0..1), speed, phase
	float Time = 0.0f;
	FVector2D Smoothed = FVector2D::ZeroVector;
};
