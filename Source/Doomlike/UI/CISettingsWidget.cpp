#include "UI/CISettingsWidget.h"
#include "CILoc.h"
#include "CIAssets.h"
#include "CIGameSettings.h"
#include "CIPlayerController.h"
#include "Blueprint/WidgetTree.h"
#include "Components/Border.h"
#include "Components/Button.h"
#include "Components/CanvasPanel.h"
#include "Components/CanvasPanelSlot.h"
#include "Components/HorizontalBox.h"
#include "Components/HorizontalBoxSlot.h"
#include "Components/ScaleBox.h"
#include "Components/ScaleBoxSlot.h"
#include "Components/SizeBox.h"
#include "Components/Slider.h"
#include "Components/TextBlock.h"
#include "Components/VerticalBox.h"
#include "Components/VerticalBoxSlot.h"
#include "Engine/Engine.h"
#include "GameFramework/GameUserSettings.h"
#include "Kismet/GameplayStatics.h"
#include "Kismet/KismetSystemLibrary.h"

namespace
{
	// "Tam ekran" is borderless fullscreen: exclusive fullscreen at another resolution moved the menu's click areas.
	const EWindowMode::Type WindowModes[] = { EWindowMode::WindowedFullscreen, EWindowMode::Windowed };
	constexpr float LabelWidth = 330.0f;
	constexpr float ControlWidth = 440.0f;

	FText WindowModeName(int32 Index)
	{
		switch (Index)
		{
		case 0: return CILoc::T(TEXT("Tam ekran"));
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
}

void UCISettingsWidget::NativeOnInitialized()
{
	Super::NativeOnInitialized();
	SetIsFocusable(true);
}

void UCISettingsWidget::Bind(UButton* Button, const TCHAR* Function)
{
	FScriptDelegate Delegate;
	Delegate.BindUFunction(this, FName(Function));
	Button->OnClicked.Add(Delegate);
}

UWidget* UCISettingsWidget::MakeLabel(const FText& Text, float Width, int32 Size, const FLinearColor& Color, bool bCenter, UTextBlock** OutText)
{
	// Text never spills out of its box: it shrinks to fit the width (long translations, long key names).
	UTextBlock* Block = MakeText(Text, Size, Color, bCenter);
	Block->SetJustification(bCenter ? ETextJustify::Center : ETextJustify::Left);
	UScaleBox* Scale = WidgetTree->ConstructWidget<UScaleBox>(UScaleBox::StaticClass());
	Scale->SetStretch(EStretch::ScaleToFit);
	Scale->SetStretchDirection(EStretchDirection::DownOnly);
	if (UScaleBoxSlot* FitSlot = Cast<UScaleBoxSlot>(Scale->AddChild(Block)))
	{
		FitSlot->SetHorizontalAlignment(bCenter ? HAlign_Center : HAlign_Left);
		FitSlot->SetVerticalAlignment(VAlign_Center);
	}
	USizeBox* Box = WidgetTree->ConstructWidget<USizeBox>(USizeBox::StaticClass());
	Box->SetWidthOverride(Width);
	Box->SetHeightOverride(Size * 1.4f);
	Box->AddChild(Scale);
	if (OutText)
	{
		*OutText = Block;
	}
	return Box;
}

UVerticalBox* UCISettingsWidget::MakePage()
{
	UVerticalBox* Page = WidgetTree->ConstructWidget<UVerticalBox>(UVerticalBox::StaticClass());
	Pages.Add(Page);
	return Page;
}

void UCISettingsWidget::AddRow(UVerticalBox* Page, const FText& Label, UWidget* Control)
{
	UHorizontalBox* Row = WidgetTree->ConstructWidget<UHorizontalBox>(UHorizontalBox::StaticClass());
	if (UHorizontalBoxSlot* S = Row->AddChildToHorizontalBox(MakeLabel(Label, LabelWidth, 20, CIColors::Ice())))
	{
		S->SetVerticalAlignment(VAlign_Center);
		S->SetPadding(FMargin(0.0f, 0.0f, 20.0f, 0.0f));
	}
	if (UHorizontalBoxSlot* S = Row->AddChildToHorizontalBox(Control))
	{
		S->SetVerticalAlignment(VAlign_Center);
	}
	if (UVerticalBoxSlot* S = Page->AddChildToVerticalBox(Row))
	{
		S->SetPadding(FMargin(0.0f, 5.0f));
	}
}

USlider* UCISettingsWidget::AddSlider(UVerticalBox* Page, const FText& Label, float Min, float Max, float Value, TObjectPtr<UTextBlock>& OutValue)
{
	UHorizontalBox* Control = WidgetTree->ConstructWidget<UHorizontalBox>(UHorizontalBox::StaticClass());
	USlider* Slider = WidgetTree->ConstructWidget<USlider>(USlider::StaticClass());
	Slider->SetMinValue(Min);
	Slider->SetMaxValue(Max);
	Slider->SetValue(Value);
	Slider->SetSliderBarColor(CIColors::Dim());
	Slider->SetSliderHandleColor(CIColors::Cyan());
	USizeBox* SliderBox = WidgetTree->ConstructWidget<USizeBox>(USizeBox::StaticClass());
	SliderBox->SetWidthOverride(ControlWidth - 120.0f);
	SliderBox->SetHeightOverride(36.0f);
	SliderBox->AddChild(Slider);
	if (UHorizontalBoxSlot* S = Control->AddChildToHorizontalBox(SliderBox)) { S->SetVerticalAlignment(VAlign_Center); }
	UTextBlock* ValueText = nullptr;
	if (UHorizontalBoxSlot* S = Control->AddChildToHorizontalBox(MakeLabel(FText::GetEmpty(), 120.0f, 20, CIColors::Gold(), true, &ValueText)))
	{
		S->SetVerticalAlignment(VAlign_Center);
	}
	OutValue = ValueText;
	AddRow(Page, Label, Control);
	return Slider;
}

void UCISettingsWidget::AddCycle(UVerticalBox* Page, const FText& Label, const TCHAR* PrevFunction, const TCHAR* NextFunction, TObjectPtr<UTextBlock>& OutValue)
{
	// [<] [ value in its box ] [>]
	UHorizontalBox* Control = WidgetTree->ConstructWidget<UHorizontalBox>(UHorizontalBox::StaticClass());
	UButton* Prev = nullptr;
	UButton* Next = nullptr;
	Control->AddChildToHorizontalBox(MakeButton(FText::FromString(TEXT("<")), Prev, 56.0f, 20));
	UBorder* ValueBox = WidgetTree->ConstructWidget<UBorder>(UBorder::StaticClass());
	ValueBox->SetBrush(CIBrush::Box(TEXT("BtnOff"), 5.0f, CIColors::Button()));
	ValueBox->SetPadding(FMargin(10.0f, 0.0f));
	ValueBox->SetHorizontalAlignment(HAlign_Center);
	ValueBox->SetVerticalAlignment(VAlign_Center);
	UTextBlock* ValueText = nullptr;
	ValueBox->SetContent(MakeLabel(FText::GetEmpty(), ControlWidth - 112.0f - 20.0f - 16.0f, 20, CIColors::Gold(), true, &ValueText));
	USizeBox* ValueSize = WidgetTree->ConstructWidget<USizeBox>(USizeBox::StaticClass());
	ValueSize->SetWidthOverride(ControlWidth - 112.0f - 16.0f);
	ValueSize->SetHeightOverride(44.0f);
	ValueSize->AddChild(ValueBox);
	if (UHorizontalBoxSlot* S = Control->AddChildToHorizontalBox(ValueSize)) { S->SetPadding(FMargin(8.0f, 0.0f)); S->SetVerticalAlignment(VAlign_Center); }
	Control->AddChildToHorizontalBox(MakeButton(FText::FromString(TEXT(">")), Next, 56.0f, 20));
	Bind(Prev, PrevFunction);
	Bind(Next, NextFunction);
	OutValue = ValueText;
	AddRow(Page, Label, Control);
}

void UCISettingsWidget::BuildWidget(UCanvasPanel* Root)
{
	UCIGameSettings* Settings = UCIGameSettings::Get();
	if (UGameUserSettings* User = GEngine ? GEngine->GetGameUserSettings() : nullptr)
	{
		Resolutions.Reset();
		UKismetSystemLibrary::GetSupportedFullscreenResolutions(Resolutions);
		const FIntPoint CurrentRes = User->GetScreenResolution();
		ResolutionIndex = Resolutions.IndexOfByKey(CurrentRes);
		if (ResolutionIndex == INDEX_NONE)
		{
			Resolutions.Add(CurrentRes);
			ResolutionIndex = Resolutions.Num() - 1;
		}
		const EWindowMode::Type Mode = User->GetFullscreenMode();
		WindowModeIndex = Mode == EWindowMode::Windowed ? 1 : 0;
		const int32 Level = User->GetOverallScalabilityLevel();
		Quality = Level < 0 ? 2 : FMath::Clamp(Level, 0, 3);
		bVSync = User->IsVSyncEnabled();
	}
	Pages.Reset();
	KeyTexts.Reset();
	TabTexts.Reset();

	UBorder* Dim = WidgetTree->ConstructWidget<UBorder>(UBorder::StaticClass());
	Dim->SetBrushColor(FLinearColor(0.0f, 0.01f, 0.04f, 0.55f));
	Fill(Root, Dim);

	UBorder* Panel = MakeFrame(false, FMargin(40.0f, 26.0f));
	Place(Root, Panel, FVector2D(0.5f, 0.5f), FVector2D(0.5f, 0.5f), FVector2D::ZeroVector);
	USizeBox* PanelSize = WidgetTree->ConstructWidget<USizeBox>(USizeBox::StaticClass());
	PanelSize->SetWidthOverride(LabelWidth + ControlWidth + 20.0f);
	PanelSize->SetMinDesiredHeight(560.0f);
	Panel->SetContent(PanelSize);
	UVerticalBox* Box = WidgetTree->ConstructWidget<UVerticalBox>(UVerticalBox::StaticClass());
	PanelSize->AddChild(Box);
	auto Center = [Box](UWidget* W, float Bottom)
	{
		if (UVerticalBoxSlot* S = Box->AddChildToVerticalBox(W))
		{
			S->SetHorizontalAlignment(HAlign_Center);
			S->SetPadding(FMargin(0.0f, 0.0f, 0.0f, Bottom));
		}
	};
	Center(MakeBanner(FText::FromString(TEXT("AYARLAR")), 30), 14.0f);

	// --- tabs
	UHorizontalBox* Tabs = WidgetTree->ConstructWidget<UHorizontalBox>(UHorizontalBox::StaticClass());
	const TCHAR* TabNames[] = { TEXT("GENEL"), TEXT("OYNANI\u015E"), TEXT("G\u00D6R\u00DCNT\u00DC"), TEXT("TU\u015ELAR"), TEXT("D\u0130L") };
	for (int32 i = 0; i < 5; ++i)
	{
		UButton* Tab = nullptr;
		USizeBox* Entry = MakeButton(FText::GetEmpty(), Tab, 150.0f, 20);
		UTextBlock* TabText = nullptr;
		Tab->SetContent(MakeLabel(FText::FromString(TabNames[i]), 122.0f, 20, CIColors::Ice(), true, &TabText));
		TabTexts.Add(TabText);
		Bind(Tab, *FString::Printf(TEXT("OnTab%d"), i));
		if (UHorizontalBoxSlot* S = Tabs->AddChildToHorizontalBox(Entry)) { S->SetPadding(FMargin(4.0f, 0.0f)); }
	}
	Center(Tabs, 8.0f);
	Center(MakeDivider(LabelWidth + ControlWidth), 12.0f);

	// --- GENEL
	{
		UVerticalBox* Page = MakePage();
		AddSlider(Page, FText::FromString(TEXT("Ana ses")), 0.0f, 1.0f, Settings->MasterVolume, MasterValue)->OnValueChanged.AddDynamic(this, &UCISettingsWidget::OnMasterChanged);
		AddSlider(Page, FText::FromString(TEXT("M\u00FCzik")), 0.0f, 1.0f, Settings->MusicVolume, MusicValue)->OnValueChanged.AddDynamic(this, &UCISettingsWidget::OnMusicChanged);
		AddSlider(Page, FText::FromString(TEXT("Efektler")), 0.0f, 1.0f, Settings->SfxVolume, SfxValue)->OnValueChanged.AddDynamic(this, &UCISettingsWidget::OnSfxChanged);
		AddSlider(Page, FText::FromString(TEXT("Fare hassasiyeti")), 0.2f, 3.0f, Settings->MouseSensitivity, SensitivityValue)->OnValueChanged.AddDynamic(this, &UCISettingsWidget::OnSensitivityChanged);
		AddSlider(Page, FText::FromString(TEXT("G\u00F6r\u00FC\u015F a\u00E7\u0131s\u0131 (FOV)")), 70.0f, 120.0f, Settings->FieldOfView, FovValue)->OnValueChanged.AddDynamic(this, &UCISettingsWidget::OnFovChanged);
		Box->AddChildToVerticalBox(Page);
	}
	// --- OYNANIS
	{
		UVerticalBox* Page = MakePage();
		AddSlider(Page, FText::FromString(TEXT("Ekran sars\u0131nt\u0131s\u0131")), 0.0f, 1.0f, Settings->ShakeScale, ShakeValue)->OnValueChanged.AddDynamic(this, &UCISettingsWidget::OnShakeChanged);
		AddSlider(Page, FText::FromString(TEXT("Silah sallanmas\u0131")), 0.0f, 1.0f, Settings->BobScale, BobValue)->OnValueChanged.AddDynamic(this, &UCISettingsWidget::OnBobChanged);
		AddSlider(Page, FText::FromString(TEXT("Hasar parlamas\u0131")), 0.0f, 1.0f, Settings->FlashScale, FlashValue)->OnValueChanged.AddDynamic(this, &UCISettingsWidget::OnFlashChanged);
		AddSlider(Page, FText::FromString(TEXT("Gamepad hassasiyeti")), 0.3f, 2.5f, Settings->GamepadSensitivity, PadValue)->OnValueChanged.AddDynamic(this, &UCISettingsWidget::OnPadChanged);
		AddCycle(Page, FText::FromString(TEXT("Dikey bak\u0131\u015F\u0131 ters \u00E7evir")), TEXT("OnInvertToggle"), TEXT("OnInvertToggle"), InvertValue);
		AddCycle(Page, FText::FromString(TEXT("Ni\u015Fang\u00E2h rengi")), TEXT("OnCrosshairPrev"), TEXT("OnCrosshairNext"), CrosshairValue);
		AddCycle(Page, FText::FromString(TEXT("Oynan\u0131\u015F ipu\u00E7lar\u0131")), TEXT("OnHintsToggle"), TEXT("OnHintsToggle"), HintsValue);
		Box->AddChildToVerticalBox(Page);
	}
	// --- GORUNTU
	{
		UVerticalBox* Page = MakePage();
		AddCycle(Page, FText::FromString(TEXT("\u00C7\u00F6z\u00FCn\u00FCrl\u00FCk")), TEXT("OnResolutionPrev"), TEXT("OnResolutionNext"), ResolutionValue);
		AddCycle(Page, FText::FromString(TEXT("Ekran modu")), TEXT("OnWindowModePrev"), TEXT("OnWindowModeNext"), WindowModeValue);
		AddCycle(Page, FText::FromString(TEXT("Grafik kalitesi")), TEXT("OnQualityPrev"), TEXT("OnQualityNext"), QualityValue);
		AddCycle(Page, FText::FromString(TEXT("Dikey senkron (VSync)")), TEXT("OnVSyncToggle"), TEXT("OnVSyncToggle"), VSyncValue);
		AddCycle(Page, FText::FromString(TEXT("FPS g\u00F6stergesi")), TEXT("OnFpsToggle"), TEXT("OnFpsToggle"), FpsValue);
		Box->AddChildToVerticalBox(Page);
	}
	// --- TUSLAR
	{
		UVerticalBox* Page = MakePage();
		UHorizontalBox* Columns = WidgetTree->ConstructWidget<UHorizontalBox>(UHorizontalBox::StaticClass());
		for (int32 Col = 0; Col < 2; ++Col)
		{
			UVerticalBox* Column = WidgetTree->ConstructWidget<UVerticalBox>(UVerticalBox::StaticClass());
			for (int32 i = Col * 6; i < Col * 6 + 6; ++i)
			{
				UHorizontalBox* Row = WidgetTree->ConstructWidget<UHorizontalBox>(UHorizontalBox::StaticClass());
				if (UHorizontalBoxSlot* S = Row->AddChildToHorizontalBox(MakeLabel(UCIGameSettings::BindingLabel(i), 180.0f, 18, CIColors::Ice())))
				{
					S->SetVerticalAlignment(VAlign_Center);
					S->SetPadding(FMargin(0.0f, 0.0f, 10.0f, 0.0f));
				}
				UButton* KeyButton = nullptr;
				USizeBox* Entry = MakeButton(FText::GetEmpty(), KeyButton, 200.0f, 18);
				UTextBlock* KeyText = nullptr;
				KeyButton->SetContent(MakeLabel(FText::GetEmpty(), 172.0f, 18, CIColors::Gold(), true, &KeyText));
				KeyTexts.Add(KeyText);
				Bind(KeyButton, *FString::Printf(TEXT("OnKey%d"), i));
				Row->AddChildToHorizontalBox(Entry);
				if (UVerticalBoxSlot* S = Column->AddChildToVerticalBox(Row)) { S->SetPadding(FMargin(0.0f, 4.0f)); }
			}
			if (UHorizontalBoxSlot* S = Columns->AddChildToHorizontalBox(Column)) { S->SetPadding(FMargin(Col == 0 ? 0.0f : 30.0f, 0.0f, 0.0f, 0.0f)); }
		}
		if (UVerticalBoxSlot* S = Page->AddChildToVerticalBox(Columns)) { S->SetHorizontalAlignment(HAlign_Center); }
		UTextBlock* Hint = MakeText(FText::FromString(TEXT("Bir tu\u015Fa t\u0131kla, sonra yeni tu\u015Fa bas. Esc vazge\u00E7er. Ayn\u0131 tu\u015F iki i\u015Fe atanmaz.")), 15, CIColors::Dim(), false);
		Hint->SetAutoWrapText(true);
		Hint->SetJustification(ETextJustify::Center);
		if (UVerticalBoxSlot* S = Page->AddChildToVerticalBox(Hint)) { S->SetHorizontalAlignment(HAlign_Center); S->SetPadding(FMargin(0.0f, 10.0f, 0.0f, 0.0f)); }
		Box->AddChildToVerticalBox(Page);
	}
	// --- DIL
	{
		UVerticalBox* Page = MakePage();
		for (int32 i = 0; i < CILoc::NumLanguages; ++i)
		{
			UButton* Pick = nullptr;
			USizeBox* Entry = MakeButton(FText::GetEmpty(), Pick, 420.0f, 24);
			const bool bCurrent = CILoc::Language() == i;
			Pick->SetContent(MakeLabel(FText::FromString((bCurrent ? FString(TEXT("\u2022  ")) : FString()) + CILoc::LanguageName(i).ToString()
				+ (bCurrent ? FString(TEXT("  \u2022")) : FString())), 380.0f, 24, bCurrent ? CIColors::Gold() : CIColors::Ice(), true));
			Bind(Pick, *FString::Printf(TEXT("OnLanguage%d"), i));
			if (UVerticalBoxSlot* S = Page->AddChildToVerticalBox(Entry)) { S->SetHorizontalAlignment(HAlign_Center); S->SetPadding(FMargin(0.0f, 6.0f)); }
		}
		Box->AddChildToVerticalBox(Page);
	}

	// --- bottom buttons
	UHorizontalBox* Buttons = WidgetTree->ConstructWidget<UHorizontalBox>(UHorizontalBox::StaticClass());
	UButton* Apply = nullptr;
	UButton* Defaults = nullptr;
	UButton* Back = nullptr;
	if (UHorizontalBoxSlot* S = Buttons->AddChildToHorizontalBox(MakeButton(FText::FromString(TEXT("UYGULA")), Apply, 230.0f, 22))) { S->SetPadding(FMargin(8.0f, 0.0f)); }
	USizeBox* DefaultsBox = MakeButton(FText::FromString(TEXT("VARSAYILAN")), Defaults, 230.0f, 22);
	if (UHorizontalBoxSlot* S = Buttons->AddChildToHorizontalBox(DefaultsBox)) { S->SetPadding(FMargin(8.0f, 0.0f)); }
	if (UHorizontalBoxSlot* S = Buttons->AddChildToHorizontalBox(MakeButton(FText::FromString(TEXT("GER\u0130")), Back, 230.0f, 22))) { S->SetPadding(FMargin(8.0f, 0.0f)); }
	DefaultKeysButton = DefaultsBox;
	Apply->OnClicked.AddDynamic(this, &UCISettingsWidget::OnApplyClicked);
	Defaults->OnClicked.AddDynamic(this, &UCISettingsWidget::OnDefaultKeysClicked);
	Back->OnClicked.AddDynamic(this, &UCISettingsWidget::OnBackClicked);
	if (UVerticalBoxSlot* S = Box->AddChildToVerticalBox(WidgetTree->ConstructWidget<UVerticalBox>(UVerticalBox::StaticClass())))
	{
		S->SetSize(FSlateChildSize(ESlateSizeRule::Fill));
	}
	Center(Buttons, 0.0f);
	StatusText = MakeText(FText::GetEmpty(), 16, CIColors::Gold(), false);
	if (UVerticalBoxSlot* S = Box->AddChildToVerticalBox(StatusText))
	{
		S->SetHorizontalAlignment(HAlign_Center);
		S->SetPadding(FMargin(0.0f, 8.0f, 0.0f, 0.0f));
	}

	ShowTab(CurrentTab);
	RefreshLabels();
}

void UCISettingsWidget::RebuildAll()
{
	if (UCanvasPanel* Root = Cast<UCanvasPanel>(WidgetTree->RootWidget))
	{
		Root->ClearChildren();
		BuildWidget(Root);
	}
}

void UCISettingsWidget::ShowTab(int32 Tab)
{
	if (RebindIndex >= 0)
	{
		RebindIndex = -1;
	}
	if (CurrentTab != Tab && Pages.Num() > 0)
	{
		PlayClickSound();
	}
	CurrentTab = FMath::Clamp(Tab, 0, 4);
	for (int32 i = 0; i < Pages.Num(); ++i)
	{
		Pages[i]->SetVisibility(i == CurrentTab ? ESlateVisibility::Visible : ESlateVisibility::Collapsed);
	}
	for (int32 i = 0; i < TabTexts.Num(); ++i)
	{
		TabTexts[i]->SetColorAndOpacity(FSlateColor(i == CurrentTab ? CIColors::Gold() : CIColors::Ice()));
	}
	if (DefaultKeysButton)
	{
		DefaultKeysButton->SetVisibility(CurrentTab == 3 ? ESlateVisibility::Visible : ESlateVisibility::Collapsed);
	}
	RefreshLabels();
}

void UCISettingsWidget::RefreshLabels()
{
	const UCIGameSettings* Settings = UCIGameSettings::Get();
	if (MasterValue) MasterValue->SetText(Percent(Settings->MasterVolume));
	if (MusicValue) MusicValue->SetText(Percent(Settings->MusicVolume));
	if (SfxValue) SfxValue->SetText(Percent(Settings->SfxVolume));
	if (SensitivityValue) SensitivityValue->SetText(FText::FromString(FString::Printf(TEXT("%.1fx"), Settings->MouseSensitivity)));
	if (ShakeValue) ShakeValue->SetText(Percent(Settings->ShakeScale));
	if (BobValue) BobValue->SetText(Percent(Settings->BobScale));
	if (FlashValue) FlashValue->SetText(Percent(Settings->FlashScale));
	if (PadValue) PadValue->SetText(FText::FromString(FString::Printf(TEXT("%.1fx"), Settings->GamepadSensitivity)));
	if (InvertValue) InvertValue->SetText(CILoc::T(Settings->bInvertY ? TEXT("A\u00E7\u0131k") : TEXT("Kapal\u0131")));
	if (HintsValue) HintsValue->SetText(CILoc::T(Settings->bHints ? TEXT("A\u00E7\u0131k") : TEXT("Kapal\u0131")));
	if (CrosshairValue)
	{
		CrosshairValue->SetText(UCIGameSettings::CrosshairName(Settings->Crosshair));
		CrosshairValue->SetColorAndOpacity(FSlateColor(Settings->Crosshair == 0 || Settings->Crosshair == 4 ? CIColors::Gold() : Settings->CrosshairColor()));
	}
	if (FovValue) FovValue->SetText(FText::AsNumber(FMath::RoundToInt(Settings->FieldOfView)));
	if (ResolutionValue && Resolutions.IsValidIndex(ResolutionIndex))
	{
		ResolutionValue->SetText(FText::FromString(FString::Printf(TEXT("%d x %d"), Resolutions[ResolutionIndex].X, Resolutions[ResolutionIndex].Y)));
	}
	if (WindowModeValue) WindowModeValue->SetText(WindowModeName(WindowModeIndex));
	if (QualityValue) QualityValue->SetText(QualityName(Quality));
	if (VSyncValue) VSyncValue->SetText(CILoc::T(bVSync ? TEXT("A\u00E7\u0131k") : TEXT("Kapal\u0131")));
	if (FpsValue) FpsValue->SetText(CILoc::T(Settings->bShowFPS ? TEXT("A\u00E7\u0131k") : TEXT("Kapal\u0131")));
	for (int32 i = 0; i < KeyTexts.Num(); ++i)
	{
		if (i == RebindIndex)
		{
			KeyTexts[i]->SetText(CILoc::T(TEXT("Bir tu\u015Fa bas...")));
			KeyTexts[i]->SetColorAndOpacity(FSlateColor(CIColors::Cyan()));
		}
		else
		{
			KeyTexts[i]->SetText(FText::FromString(UCIGameSettings::KeyName(Settings->GetKey(i))));
			KeyTexts[i]->SetColorAndOpacity(FSlateColor(CIColors::Gold()));
		}
	}
}

void UCISettingsWidget::OnMasterChanged(float Value) { UCIGameSettings::Get()->MasterVolume = Value; FCIAudio::UpdateMusicVolume(); RefreshLabels(); }
void UCISettingsWidget::OnMusicChanged(float Value) { UCIGameSettings::Get()->MusicVolume = Value; FCIAudio::UpdateMusicVolume(); RefreshLabels(); }
void UCISettingsWidget::OnSfxChanged(float Value) { UCIGameSettings::Get()->SfxVolume = Value; RefreshLabels(); }
void UCISettingsWidget::OnSensitivityChanged(float Value) { UCIGameSettings::Get()->MouseSensitivity = Value; RefreshLabels(); }
void UCISettingsWidget::OnFovChanged(float Value) { UCIGameSettings::Get()->FieldOfView = FMath::RoundToFloat(Value); RefreshLabels(); }

void UCISettingsWidget::OnShakeChanged(float Value) { UCIGameSettings::Get()->ShakeScale = Value; RefreshLabels(); }
void UCISettingsWidget::OnBobChanged(float Value) { UCIGameSettings::Get()->BobScale = Value; RefreshLabels(); }
void UCISettingsWidget::OnFlashChanged(float Value) { UCIGameSettings::Get()->FlashScale = Value; RefreshLabels(); }
void UCISettingsWidget::OnPadChanged(float Value) { UCIGameSettings::Get()->GamepadSensitivity = Value; RefreshLabels(); }

void UCISettingsWidget::OnInvertToggle()
{
	PlayClickSound();
	UCIGameSettings::Get()->bInvertY = !UCIGameSettings::Get()->bInvertY;
	RefreshLabels();
}

void UCISettingsWidget::OnHintsToggle()
{
	PlayClickSound();
	UCIGameSettings* Settings = UCIGameSettings::Get();
	Settings->bHints = !Settings->bHints;
	Settings->HintsSeen = 0;   // switched on again: show them all once more
	RefreshLabels();
}

void UCISettingsWidget::StepCrosshair(int32 Dir)
{
	PlayClickSound();
	UCIGameSettings* Settings = UCIGameSettings::Get();
	Settings->Crosshair = (Settings->Crosshair + Dir + UCIGameSettings::NumCrosshairs) % UCIGameSettings::NumCrosshairs;
	RefreshLabels();
}

void UCISettingsWidget::StepResolution(int32 Dir)
{
	PlayClickSound();
	if (Resolutions.Num() > 0)
	{
		ResolutionIndex = (ResolutionIndex + Dir + Resolutions.Num()) % Resolutions.Num();
	}
	RefreshLabels();
}

void UCISettingsWidget::StepWindowMode(int32 Dir)
{
	PlayClickSound();
	WindowModeIndex = (WindowModeIndex + Dir + 2) % 2;
	RefreshLabels();
}

void UCISettingsWidget::StepQuality(int32 Dir)
{
	PlayClickSound();
	Quality = (Quality + Dir + 4) % 4;
	RefreshLabels();
}

void UCISettingsWidget::OnVSyncToggle()
{
	PlayClickSound();
	bVSync = !bVSync;
	RefreshLabels();
}

void UCISettingsWidget::OnFpsToggle()
{
	PlayClickSound();
	UCIGameSettings* Settings = UCIGameSettings::Get();
	Settings->bShowFPS = !Settings->bShowFPS;
	Settings->Save();
	RefreshLabels();
}

void UCISettingsWidget::PickLanguage(int32 Language)
{
	PlayClickSound();
	UCIGameSettings* Settings = UCIGameSettings::Get();
	if (Settings->Language == Language)
	{
		return;
	}
	Settings->Language = Language;
	Settings->Save();
	bLanguageChanged = true;
	RebuildAll();  // every label of this screen in the new language right away
	SetKeyboardFocus();
}

void UCISettingsWidget::BeginRebind(int32 Index)
{
	PlayClickSound();
	RebindIndex = Index;
	RefreshLabels();
	SetKeyboardFocus();
}

void UCISettingsWidget::FinishRebind(const FKey& Key)
{
	if (RebindIndex < 0)
	{
		return;
	}
	if (Key.IsValid() && Key != EKeys::Escape && Key != EKeys::P && !Key.IsGamepadKey())
	{
		UCIGameSettings::Get()->SetKey(RebindIndex, Key);
		UCIGameSettings::Get()->Save();
		if (ACIPlayerController* PC = Cast<ACIPlayerController>(GetOwningPlayer()))
		{
			PC->ApplyUserSettings();
		}
	}
	RebindIndex = -1;
	PlayClickSound();
	RefreshLabels();
}

FReply UCISettingsWidget::NativeOnPreviewKeyDown(const FGeometry& InGeometry, const FKeyEvent& InKeyEvent)
{
	if (RebindIndex >= 0)
	{
		FinishRebind(InKeyEvent.GetKey());
		return FReply::Handled();
	}
	return Super::NativeOnPreviewKeyDown(InGeometry, InKeyEvent);
}

FReply UCISettingsWidget::NativeOnPreviewMouseButtonDown(const FGeometry& InGeometry, const FPointerEvent& InMouseEvent)
{
	if (RebindIndex >= 0)
	{
		FinishRebind(InMouseEvent.GetEffectingButton());
		return FReply::Handled();
	}
	return Super::NativeOnPreviewMouseButtonDown(InGeometry, InMouseEvent);
}

FReply UCISettingsWidget::NativeOnMouseWheel(const FGeometry& InGeometry, const FPointerEvent& InMouseEvent)
{
	if (RebindIndex >= 0)
	{
		FinishRebind(InMouseEvent.GetWheelDelta() > 0.0f ? EKeys::MouseScrollUp : EKeys::MouseScrollDown);
		return FReply::Handled();
	}
	return Super::NativeOnMouseWheel(InGeometry, InMouseEvent);
}

void UCISettingsWidget::OnDefaultKeysClicked()
{
	PlayClickSound();
	UCIGameSettings::Get()->ResetKeys();
	UCIGameSettings::Get()->Save();
	if (ACIPlayerController* PC = Cast<ACIPlayerController>(GetOwningPlayer()))
	{
		PC->ApplyUserSettings();
	}
	RefreshLabels();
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
		User->SetFullscreenMode(WindowModes[FMath::Clamp(WindowModeIndex, 0, 1)]);
		if (WindowModeIndex == 0)
		{
			User->SetScreenResolution(User->GetDesktopResolution());  // borderless always fills the monitor
		}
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
	RebindIndex = -1;
	UCIGameSettings::Get()->Save();
	if (ACIPlayerController* PC = Cast<ACIPlayerController>(GetOwningPlayer()))
	{
		PC->ApplyUserSettings();
	}
	if (bLanguageChanged)
	{
		bLanguageChanged = false;
		const FString Level = UGameplayStatics::GetCurrentLevelName(this, true);
		if (Level.Contains(TEXT("MainMenu")))
		{
			// The menu's labels are built once: reopen it in the new language.
			UGameplayStatics::OpenLevel(this, FName(*Level));
			return;
		}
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
