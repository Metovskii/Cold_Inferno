#pragma once

#include "CoreMinimal.h"
#include "UI/CIWidgetBase.h"
#include "CIEndScreenWidget.generated.h"

/** Victory or death screen: title, run stats and two choices (restart / main menu). */
UCLASS()
class DOOMLIKE_API UCIEndScreenWidget : public UCIWidgetBase
{
	GENERATED_BODY()

public:
	/** Set before AddToViewport. */
	bool bVictory = false;
	int32 Kills = 0;
	int32 Deaths = 0;
	float Seconds = 0.0f;
	int32 Secrets = 0;
	int32 SecretsTotal = 0;
	int32 Difficulty = 1;
	bool bStarSecrets = false;
	bool bStarNoDeath = false;
	bool bStarTime = false;
	/** Leaderboard place (1-5), 0 = not on the board. */
	int32 Rank = 0;
	/** Endless arena: the wave reached (0 = campaign). */
	int32 EndlessWave = 0;
	bool bEndlessRecord = false;
	/** The demo chapter: no records, a word about the full game instead. */
	bool bShowcase = false;
	/** The restart goes back to a checkpoint and not to the start of the chapter. */
	bool bCheckpoint = false;
protected:
	virtual void BuildWidget(UCanvasPanel* Root) override;
	virtual void NativeOnInitialized() override;

	UFUNCTION() void OnRestartClicked();
	UFUNCTION() void OnMainMenuClicked();
};
