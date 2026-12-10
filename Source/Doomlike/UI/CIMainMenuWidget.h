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

	UFUNCTION() void OnNewGameClicked();
	UFUNCTION() void OnSettingsClicked();
	UFUNCTION() void OnQuitClicked();
	UFUNCTION() void OnDifficultyClicked();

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
};
