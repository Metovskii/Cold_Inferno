#pragma once

#include "CoreMinimal.h"
#include "UI/CIWidgetBase.h"
#include "CISettingsWidget.generated.h"

class UButton;
class UCheckBox;
class USlider;
class UTextBlock;
class UVerticalBox;

/** Settings screen: audio, mouse sensitivity, FOV, resolution, window mode, graphics quality, VSync. */
UCLASS()
class DOOMLIKE_API UCISettingsWidget : public UCIWidgetBase
{
	GENERATED_BODY()

public:
	/** Called after the screen closes itself with the back button or Esc. */
	FSimpleDelegate OnClosed;

	void Close();

protected:
	virtual void BuildWidget(UCanvasPanel* Root) override;
	virtual void NativeOnInitialized() override;
	virtual FReply NativeOnKeyDown(const FGeometry& InGeometry, const FKeyEvent& InKeyEvent) override;

	UFUNCTION() void OnMasterChanged(float Value);
	UFUNCTION() void OnMusicChanged(float Value);
	UFUNCTION() void OnSfxChanged(float Value);
	UFUNCTION() void OnSensitivityChanged(float Value);
	UFUNCTION() void OnFovChanged(float Value);
	UFUNCTION() void OnResolutionClicked();
	UFUNCTION() void OnWindowModeClicked();
	UFUNCTION() void OnQualityClicked();
	UFUNCTION() void OnVSyncChanged(bool bIsChecked);
	UFUNCTION() void OnApplyClicked();
	UFUNCTION() void OnBackClicked();

private:
	USlider* AddSliderRow(UVerticalBox* Box, const FText& Label, float Min, float Max, float Value, UTextBlock*& OutValue);
	UButton* AddCycleRow(UVerticalBox* Box, const FText& Label, UTextBlock*& OutValue);
	void RefreshLabels();

	UPROPERTY(Transient) TObjectPtr<UTextBlock> MasterValue;
	UPROPERTY(Transient) TObjectPtr<UTextBlock> MusicValue;
	UPROPERTY(Transient) TObjectPtr<UTextBlock> SfxValue;
	UPROPERTY(Transient) TObjectPtr<UTextBlock> SensitivityValue;
	UPROPERTY(Transient) TObjectPtr<UTextBlock> FovValue;
	UPROPERTY(Transient) TObjectPtr<UTextBlock> ResolutionValue;
	UPROPERTY(Transient) TObjectPtr<UTextBlock> WindowModeValue;
	UPROPERTY(Transient) TObjectPtr<UTextBlock> QualityValue;
	UPROPERTY(Transient) TObjectPtr<UTextBlock> StatusText;

	TArray<FIntPoint> Resolutions;
	int32 ResolutionIndex = 0;
	int32 WindowModeIndex = 0;
	int32 Quality = 2;
	bool bVSync = false;
};
