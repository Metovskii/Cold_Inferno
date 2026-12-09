#pragma once

#include "CoreMinimal.h"
#include "UI/CIWidgetBase.h"
#include "CIPauseMenuWidget.generated.h"

class UBorder;
class UCISettingsWidget;

/** Pause menu: resume, settings, main menu, quit. Opened by ACIPlayerController with Esc or P. */
UCLASS()
class DOOMLIKE_API UCIPauseMenuWidget : public UCIWidgetBase
{
	GENERATED_BODY()

public:
	void CloseSettings();

protected:
	virtual void BuildWidget(UCanvasPanel* Root) override;
	virtual void NativeOnInitialized() override;
	virtual FReply NativeOnKeyDown(const FGeometry& InGeometry, const FKeyEvent& InKeyEvent) override;

	UFUNCTION() void OnResumeClicked();
	UFUNCTION() void OnSettingsClicked();
	UFUNCTION() void OnMainMenuClicked();
	UFUNCTION() void OnQuitClicked();

	void OnSettingsClosed();

	UPROPERTY(Transient)
	TObjectPtr<UBorder> Panel;

	UPROPERTY(Transient)
	TObjectPtr<UCISettingsWidget> Settings;
};
