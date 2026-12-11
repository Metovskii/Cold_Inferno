#include "UI/CISettingsWidget.h"
#include "CILoc.h"
#include "Kismet/GameplayStatics.h"
#include "CIGameSettings.h"
#include "CIPlayerController.h"
#include "Blueprint/WidgetTree.h"
#include "Components/Border.h"
#include "Components/Button.h"
#include "Components/CanvasPanel.h"
#include "Components/CanvasPanelSlot.h"
#include "Components/CheckBox.h"
#include "Components/HorizontalBox.h"
#include "Components/HorizontalBoxSlot.h"
#include "Components/SizeBox.h"
#include "Components/Slider.h"
#include "Components/TextBlock.h"
#include "Components/VerticalBox.h"
#include "Components/VerticalBoxSlot.h"
#include "Engine/Engine.h"
#include "GameFramework/GameUserSettings.h"
#include "Kismet/KismetSystemLibrary.h"

namespace
{
	const EWindowMode::Type WindowModes[] = { EWindowMode::Fullscreen, EWindowMode::WindowedFullscreen, EWindowMode::Windowed };

	FText WindowModeName(int32 Index)
	{
		switch (Index)
		{
		case 0: return CILoc::T(TEXT("Tam ekran"));
		case 1: return CILoc::T(TEXT("\u00C7er\u00E7evesiz pencere"));
		default: return CILoc::T(TEXT("Pencere"));
		}
	}

	FText QualityName(int32 Level)
	{
		switch (Level)
		{
		case 0: return CILoc::T(TEXT("D\u00FC\u015F\u00FCk"));
		case 1: return CILoc::T(TEXT("Orta"));
		case 2: return CILoc::T(TEXT("Y\u00FCksek"));
		default: return CILoc::T(TEXT("Epik"));
		}
	}

	FText Percent(float Value)
	{
		return FText::FromString(FString::Printf(TEXT("%d%%"), FMath::RoundToInt(Value * 100.0f)));
	}

	USizeBox* Sized(UWidgetTree* Tree, UWidget* Content, float Width)
	{
		USizeBox* Box = Tree->ConstructWidget<USizeBox>(USizeBox::StaticClass());
		Box->SetWidthOverride(Width);
		Box->AddChild(Content);
		return Box;
	}

	void AddRow(UVerticalBox* Box, UWidget* Row)
	{
		if (UVerticalBoxSlot* RowSlot = Box->AddChildToVerticalBox(Row))
		{
			RowSlot->SetPadding(FMargin(0.0f, 5.0f));
		}
	}

	void AddToRow(UHorizontalBox* Row, UWidget* Widget)
	{
		if (UHorizontalBoxSlot* CellSlot = Row->AddChildToHorizontalBox(Widget))
		{
			CellSlot->SetVerticalAlignment(VAlign_Center);
			CellSlot->SetPadding(FMargin(0.0f, 0.0f, 16.0f, 0.0f));
		}
	}
}

void UCISettingsWidget::NativeOnInitialized()
{
	Super::NativeOnInitialized();
	SetIsFocusable(true);
}

USlider* UCISettingsWidget::AddSliderRow(UVerticalBox* Box, const FText& Label, float Min, float Max, float Value, UTextBlock*& OutValue)
{
	UHorizontalBox* Row = WidgetTree->ConstructWidget<UHorizontalBox>(UHorizontalBox::StaticClass());
	AddToRow(Row, Sized(WidgetTree, MakeText(Label, 22, CIColors::Ice(), false), 280.0f));

	USlider* Slider = WidgetTree->ConstructWidget<USlider>(USlider::StaticClass());
	Slider->SetMinValue(Min);
	Slider->SetMaxValue(Max);
	Slider->SetValue(Value);
	Slider->SetSliderBarColor(CIColors::Dim());
	Slider->SetSliderHandleColor(CIColors::Cyan());
	AddToRow(Row, Sized(WidgetTree, Slider, 320.0f));

	OutValue = MakeText(FText::GetEmpty(), 22, CIColors::Gold());
	AddToRow(Row, Sized(WidgetTree, OutValue, 110.0f));

	AddRow(Box, Row);
	return Slider;
}

UButton* UCISettingsWidget::AddCycleRow(UVerticalBox* Box, const FText& Label, UTextBlock*& OutValue)
{
	UHorizontalBox* Row = WidgetTree->ConstructWidget<UHorizontalBox>(UHorizontalBox::StaticClass());
	AddToRow(Row, Sized(WidgetTree, MakeText(Label, 22, CIColors::Ice(), false), 280.0f));

	UButton* Button = nullptr;
	USizeBox* ButtonBox = MakeButton(FText::FromString(TEXT("<  >")), Button, 320.0f, 20);
	AddToRow(Row, ButtonBox);

	OutValue = MakeText(FText::GetEmpty(), 22, CIColors::Gold());
	AddToRow(Row, Sized(WidgetTree, OutValue, 220.0f));

	AddRow(Box, Row);
	return Button;
}

void UCISettingsWidget::BuildWidget(UCanvasPanel* Root)
{
	UCIGameSettings* Settings = UCIGameSettings::Get();
	if (UGameUserSettings* User = GEngine ? GEngine->GetGameUserSettings() : nullptr)
	{
		UKismetSystemLibrary::GetSupportedFullscreenResolutions(Resolutions);
		const FIntPoint CurrentRes = User->GetScreenResolution();
		ResolutionIndex = Resolutions.IndexOfByKey(CurrentRes);
		if (ResolutionIndex == INDEX_NONE)
		{
			Resolutions.Add(CurrentRes);
			ResolutionIndex = Resolutions.Num() - 1;
		}
		const EWindowMode::Type Mode = User->GetFullscreenMode();
		WindowModeIndex = Mode == EWindowMode::Fullscreen ? 0 : (Mode == EWindowMode::WindowedFullscreen ? 1 : 2);
		const int32 Level = User->GetOverallScalabilityLevel();
		Quality = Level < 0 ? 2 : FMath::Clamp(Level, 0, 3);
		bVSync = User->IsVSyncEnabled();
	}

	UBorder* Panel = WidgetTree->ConstructWidget<UBorder>(UBorder::StaticClass());
	Panel->SetBrush(CIBrush::Box(TEXT("Frame"), 8.0f, CIColors::Panel()));
	Panel->SetPadding(FMargin(40.0f, 28.0f));
	Place(Root, Panel, FVector2D(0.5f, 0.5f), FVector2D(0.5f, 0.5f), FVector2D::ZeroVector);

	UVerticalBox* Box = WidgetTree->ConstructWidget<UVerticalBox>(UVerticalBox::StaticClass());
	Panel->SetContent(Box);

	UTextBlock* Title = MakeText(FText::FromString(TEXT("AYARLAR")), 40, CIColors::Cyan());
	if (UVerticalBoxSlot* TitleSlot = Box->AddChildToVerticalBox(Title))
	{
		TitleSlot->SetHorizontalAlignment(HAlign_Center);
		TitleSlot->SetPadding(FMargin(0.0f, 0.0f, 0.0f, 18.0f));
	}

	UTextBlock* Out = nullptr;
	AddSliderRow(Box, FText::FromString(TEXT("Ana ses")), 0.0f, 1.0f, Settings->MasterVolume, Out)->OnValueChanged.AddDynamic(this, &UCISettingsWidget::OnMasterChanged);
	MasterValue = Out;
	AddSliderRow(Box, FText::FromString(TEXT("Efektler")), 0.0f, 1.0f, Settings->SfxVolume, Out)->OnValueChanged.AddDynamic(this, &UCISettingsWidget::OnSfxChanged);
	SfxValue = Out;
	AddSliderRow(Box, FText::FromString(TEXT("Fare hassasiyeti")), 0.2f, 3.0f, Settings->MouseSensitivity, Out)->OnValueChanged.AddDynamic(this, &UCISettingsWidget::OnSensitivityChanged);
	SensitivityValue = Out;
	AddSliderRow(Box, FText::FromString(TEXT("G\u00F6r\u00FC\u015F a\u00E7\u0131s\u0131 (FOV)")), 70.0f, 120.0f, Settings->FieldOfView, Out)->OnValueChanged.AddDynamic(this, &UCISettingsWidget::OnFovChanged);
	FovValue = Out;

	AddCycleRow(Box, FText::FromString(TEXT("\u00C7\u00F6z\u00FCn\u00FCrl\u00FCk")), Out)->OnClicked.AddDynamic(this, &UCISettingsWidget::OnResolutionClicked);
	ResolutionValue = Out;
	AddCycleRow(Box, FText::FromString(TEXT("Ekran modu")), Out)->OnClicked.AddDynamic(this, &UCISettingsWidget::OnWindowModeClicked);
	WindowModeValue = Out;
	AddCycleRow(Box, FText::FromString(TEXT("Grafik kalitesi")), Out)->OnClicked.AddDynamic(this, &UCISettingsWidget::OnQualityClicked);
	QualityValue = Out;
	AddCycleRow(Box, FText::FromString(TEXT("Dil / Language")), Out)->OnClicked.AddDynamic(this, &UCISettingsWidget::OnLanguageClicked);
	LanguageValue = Out;

	UHorizontalBox* VSyncRow = WidgetTree->ConstructWidget<UHorizontalBox>(UHorizontalBox::StaticClass());
	AddToRow(VSyncRow, Sized(WidgetTree, MakeText(FText::FromString(TEXT("Dikey senkron (VSync)")), 22, CIColors::Ice(), false), 280.0f));
	UCheckBox* VSync = WidgetTree->ConstructWidget<UCheckBox>(UCheckBox::StaticClass());
	VSync->SetIsChecked(bVSync);
	VSync->OnCheckStateChanged.AddDynamic(this, &UCISettingsWidget::OnVSyncChanged);
	AddToRow(VSyncRow, VSync);
	AddRow(Box, VSyncRow);

	UHorizontalBox* Buttons = WidgetTree->ConstructWidget<UHorizontalBox>(UHorizontalBox::StaticClass());
	UButton* Apply = nullptr;
	UButton* Back = nullptr;
	AddToRow(Buttons, MakeButton(FText::FromString(TEXT("UYGULA")), Apply, 260.0f, 24));
	AddToRow(Buttons, MakeButton(FText::FromString(TEXT("GER\u0130")), Back, 260.0f, 24));
	Apply->OnClicked.AddDynamic(this, &UCISettingsWidget::OnApplyClicked);
	Back->OnClicked.AddDynamic(this, &UCISettingsWidget::OnBackClicked);
	if (UVerticalBoxSlot* ButtonsSlot = Box->AddChildToVerticalBox(Buttons))
	{
		ButtonsSlot->SetHorizontalAlignment(HAlign_Center);
		ButtonsSlot->SetPadding(FMargin(0.0f, 22.0f, 0.0f, 0.0f));
	}

	StatusText = MakeText(FText::GetEmpty(), 18, CIColors::Gold(), false);
	if (UVerticalBoxSlot* StatusSlot = Box->AddChildToVerticalBox(StatusText))
	{
		StatusSlot->SetHorizontalAlignment(HAlign_Center);
		StatusSlot->SetPadding(FMargin(0.0f, 10.0f, 0.0f, 0.0f));
	}

	RefreshLabels();
}

void UCISettingsWidget::RefreshLabels()
{
	const UCIGameSettings* Settings = UCIGameSettings::Get();
	if (MasterValue) MasterValue->SetText(Percent(Settings->MasterVolume));
	if (SfxValue) SfxValue->SetText(Percent(Settings->SfxVolume));
	if (SensitivityValue) SensitivityValue->SetText(FText::FromString(FString::Printf(TEXT("%.1fx"), Settings->MouseSensitivity)));
	if (FovValue) FovValue->SetText(FText::AsNumber(FMath::RoundToInt(Settings->FieldOfView)));
	if (ResolutionValue && Resolutions.IsValidIndex(ResolutionIndex))
	{
		ResolutionValue->SetText(FText::FromString(FString::Printf(TEXT("%d x %d"), Resolutions[ResolutionIndex].X, Resolutions[ResolutionIndex].Y)));
	}
	if (WindowModeValue) WindowModeValue->SetText(WindowModeName(WindowModeIndex));
	if (QualityValue) QualityValue->SetText(QualityName(Quality));
	if (LanguageValue) LanguageValue->SetText(CILoc::LanguageName(CILoc::Language()));
}

void UCISettingsWidget::OnMasterChanged(float Value) { UCIGameSettings::Get()->MasterVolume = Value; RefreshLabels(); }
void UCISettingsWidget::OnSfxChanged(float Value) { UCIGameSettings::Get()->SfxVolume = Value; RefreshLabels(); }
void UCISettingsWidget::OnSensitivityChanged(float Value) { UCIGameSettings::Get()->MouseSensitivity = Value; RefreshLabels(); }
void UCISettingsWidget::OnFovChanged(float Value) { UCIGameSettings::Get()->FieldOfView = FMath::RoundToFloat(Value); RefreshLabels(); }

void UCISettingsWidget::OnResolutionClicked()
{
	PlayClickSound();
	if (Resolutions.Num() > 0)
	{
		ResolutionIndex = (ResolutionIndex + 1) % Resolutions.Num();
	}
	RefreshLabels();
}

void UCISettingsWidget::OnWindowModeClicked()
{
	PlayClickSound();
	WindowModeIndex = (WindowModeIndex + 1) % 3;
	RefreshLabels();
}

void UCISettingsWidget::OnQualityClicked()
{
	PlayClickSound();
	Quality = (Quality + 1) % 4;
	RefreshLabels();
}

void UCISettingsWidget::OnLanguageClicked()
{
	PlayClickSound();
	UCIGameSettings* Settings = UCIGameSettings::Get();
	Settings->Language = (Settings->Language + 1) % CILoc::NumLanguages;
	Settings->Save();
	const FString Level = UGameplayStatics::GetCurrentLevelName(this, true);
	if (Level.Contains(TEXT("MainMenu")))
	{
		// The menu's labels are built once: reopen it in the new language.
		UGameplayStatics::OpenLevel(this, FName(*Level));
		return;
	}
	RefreshLabels();
}

void UCISettingsWidget::OnVSyncChanged(bool bIsChecked)
{
	bVSync = bIsChecked;
}

void UCISettingsWidget::OnApplyClicked()
{
	PlayClickSound();
	if (UGameUserSettings* User = GEngine ? GEngine->GetGameUserSettings() : nullptr)
	{
		if (Resolutions.IsValidIndex(ResolutionIndex))
		{
			User->SetScreenResolution(Resolutions[ResolutionIndex]);
		}
		User->SetFullscreenMode(WindowModes[FMath::Clamp(WindowModeIndex, 0, 2)]);
		User->SetVSyncEnabled(bVSync);
		User->SetOverallScalabilityLevel(Quality);
		User->ApplySettings(false);
	}
	UCIGameSettings::Get()->Save();
	if (ACIPlayerController* PC = Cast<ACIPlayerController>(GetOwningPlayer()))
	{
		PC->ApplyUserSettings();
	}
	if (StatusText)
	{
		StatusText->SetText(CILoc::T(TEXT("Ayarlar kaydedildi")));
	}
}

void UCISettingsWidget::OnBackClicked()
{
	PlayBackSound();
	Close();
}

void UCISettingsWidget::Close()
{
	UCIGameSettings::Get()->Save();
	if (ACIPlayerController* PC = Cast<ACIPlayerController>(GetOwningPlayer()))
	{
		PC->ApplyUserSettings();
	}
	RemoveFromParent();
	OnClosed.ExecuteIfBound();
}

FReply UCISettingsWidget::NativeOnKeyDown(const FGeometry& InGeometry, const FKeyEvent& InKeyEvent)
{
	if (InKeyEvent.GetKey() == EKeys::Escape || InKeyEvent.GetKey() == EKeys::P)
	{
		OnBackClicked();
		return FReply::Handled();
	}
	return Super::NativeOnKeyDown(InGeometry, InKeyEvent);
}
