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

protected:
	virtual void BuildWidget(UCanvasPanel* Root) override;
	virtual void NativeOnInitialized() override;

	UFUNCTION() void OnRestartClicked();
	UFUNCTION() void OnMainMenuClicked();
};
