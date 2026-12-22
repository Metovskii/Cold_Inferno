#include "UI/CIMainMenuWidget.h"
#include "CILoc.h"
#include "CIScores.h"
#include "CIRun.h"
#include "CIProgress.h"
#include "UI/CISlotsWidget.h"
#include "Components/UniformGridPanel.h"
#include "Components/UniformGridSlot.h"
#include "CIGameSettings.h"
#include "CIAssets.h"
#include "UI/CISettingsWidget.h"
#include "UI/CICreditsWidget.h"
#include "Blueprint/WidgetTree.h"
#include "Components/Border.h"
#include "Components/Button.h"
#include "Components/CanvasPanel.h"
#include "Components/CanvasPanelSlot.h"
#include "Components/Image.h"
#include "Components/SizeBox.h"
#include "Components/TextBlock.h"
#include "Components/VerticalBox.h"
#include "Components/VerticalBoxSlot.h"
#include "Engine/Texture2D.h"
#include "Kismet/GameplayStatics.h"
#include "Kismet/KismetSystemLibrary.h"
#include "Framework/Application/SlateApplication.h"

bool UCIMainMenuWidget::bTitleDone = false;

void UCIMainMenuWidget::NativeConstruct()
{
	Super::NativeConstruct();
	// Soft wind-and-pad music on the title and the menu (volume from the settings).
	FCIAudio::PlayMusic(this, CIAssets::Sound(TEXT("S_Music_Menu")), 3.0f);
}

FReply UCIMainMenuWidget::NativeOnMouseButtonDown(const FGeometry& InGeometry, const FPointerEvent& InMouseEvent)
{
	if (bWaitingStart)
	{
		PressStart();
		return FReply::Handled();
	}
	return Super::NativeOnMouseButtonDown(InGeometry, InMouseEvent);
}

FReply UCIMainMenuWidget::NativeOnKeyDown(const FGeometry& InGeometry, const FKeyEvent& InKeyEvent)
{
	if (bWaitingStart)
	{
		PressStart();
		return FReply::Handled();
	}
	return Super::NativeOnKeyDown(InGeometry, InKeyEvent);
}

void UCIMainMenuWidget::PressStart()
{
	if (!bWaitingStart || Time < 1.2f)
	{
		return;  // let the logo land first
	}
	bWaitingStart = false;
	bTitleDone = true;
	MenuShownTime = FMath::Max(0.0f, Time - 1.4f);  // the menu fades in right away
	PlayClickSound();
	if (StartPrompt)
	{
		StartPrompt->SetVisibility(ESlateVisibility::Collapsed);
	}
	if (StartCatcher)
	{
		StartCatcher->SetVisibility(ESlateVisibility::Collapsed);
	}
	if (Buttons)
	{
		Buttons->SetVisibility(ESlateVisibility::Visible);
	}
	if (BoardPanel)
	{
		BoardPanel->SetVisibility(ESlateVisibility::Visible);
	}
	SetKeyboardFocus();
}

void UCIMainMenuWidget::NativeOnInitialized()
{
	Super::NativeOnInitialized();
	SetIsFocusable(true);
}

void UCIMainMenuWidget::BuildWidget(UCanvasPanel* Root)
{
	auto AddLayer = [this, Root](const TCHAR* Name, float Parallax, float Drift) -> UImage*
	{
		UTexture2D* Tex = CIAssets::Texture(TEXT("UI"), Name);
		if (!Tex)
		{
			return nullptr;
		}
		UImage* Image = WidgetTree->ConstructWidget<UImage>(UImage::StaticClass());
		Image->SetBrushFromTexture(Tex, false);
		Image->SetVisibility(ESlateVisibility::HitTestInvisible);
		// Slightly larger than the screen so the parallax never shows an edge.
		UCanvasPanelSlot* LayerSlot = Root->AddChildToCanvas(Image);
		LayerSlot->SetAnchors(FAnchors(0.0f, 0.0f, 1.0f, 1.0f));
		const float Pad = 60.0f * Parallax + (Drift != 0.0f ? 0.0f : 0.0f);
		LayerSlot->SetOffsets(FMargin(-Pad, -Pad, -Pad, -Pad));
		Layers.Add({ Image, Parallax, Drift });
		return Image;
	};

	const bool bScene = CIAssets::Texture(TEXT("UI"), TEXT("T_Menu_Sky")) != nullptr;
	if (bScene)
	{
		AddLayer(TEXT("T_Menu_Sky"), 0.05f, 0.0f);
		AuroraLayer = AddLayer(TEXT("T_Menu_Aurora"), 0.1f, 0.0f);
		// Twinkling stars as separate little images.
		UTexture2D* StarTex = CIAssets::Texture(TEXT("UI"), TEXT("T_Menu_Star"));
		for (int32 i = 0; StarTex && i < 70; ++i)
		{
			UImage* Star = WidgetTree->ConstructWidget<UImage>(UImage::StaticClass());
			Star->SetBrushFromTexture(StarTex, false);
			Star->SetVisibility(ESlateVisibility::HitTestInvisible);
			UCanvasPanelSlot* StarSlot = Root->AddChildToCanvas(Star);
			const FVector2D P(FMath::FRand(), FMath::FRandRange(0.0f, 0.5f));
			StarSlot->SetAnchors(FAnchors(P.X, P.Y));
			StarSlot->SetAlignment(FVector2D(0.5f, 0.5f));
			StarSlot->SetAutoSize(false);
			const float Size = FMath::RandRange(1, 3) * 4.0f;
			StarSlot->SetSize(FVector2D(Size, Size));
			Stars.Add(Star);
			StarPos.Add(P);
		}
		MoonImage = AddLayer(TEXT("T_Menu_Moon"), 0.12f, 0.0f);
		AddLayer(TEXT("T_Menu_Mountains"), 0.25f, 0.0f);
		AddLayer(TEXT("T_Menu_Castle"), 0.45f, 0.0f);
		WindowsLayer = AddLayer(TEXT("T_Menu_Windows"), 0.45f, 0.0f);
		AddLayer(TEXT("T_Menu_Fog"), 0.6f, 18.0f);
		AddLayer(TEXT("T_Menu_Fore"), 0.9f, 0.0f);
		UTexture2D* FlakeTex = CIAssets::Texture(TEXT("UI"), TEXT("T_Menu_Flake"));
		for (int32 i = 0; FlakeTex && i < 110; ++i)
		{
			UImage* Flake = WidgetTree->ConstructWidget<UImage>(UImage::StaticClass());
			Flake->SetBrushFromTexture(FlakeTex, false);
			Flake->SetVisibility(ESlateVisibility::HitTestInvisible);
			UCanvasPanelSlot* FlakeSlot = Root->AddChildToCanvas(Flake);
			FlakeSlot->SetAnchors(FAnchors(0.0f, 0.0f));
			FlakeSlot->SetAutoSize(false);
			const float Size = FMath::RandRange(1, 3) * 4.0f;
			FlakeSlot->SetSize(FVector2D(Size, Size));
			Flakes.Add(Flake);
			FlakeState.Add(FVector4(FMath::FRand(), FMath::FRand(), FMath::FRandRange(0.04f, 0.12f) * (Size / 8.0f + 0.5f), FMath::FRandRange(0.0f, 6.28f)));
		}
		AddLayer(TEXT("T_Menu_Vignette"), 0.0f, 0.0f);
	}
	else if (UTexture2D* Background = CIAssets::Texture(TEXT("UI"), TEXT("T_MenuBG")))
	{
		UImage* BackgroundImage = WidgetTree->ConstructWidget<UImage>(UImage::StaticClass());
		BackgroundImage->SetBrushFromTexture(Background, false);
		Fill(Root, BackgroundImage);
	}

	if (UTexture2D* Logo = CIAssets::Texture(TEXT("UI"), TEXT("T_Logo")))
	{
		LogoImage = WidgetTree->ConstructWidget<UImage>(UImage::StaticClass());
		LogoImage->SetBrushFromTexture(Logo, false);
		UCanvasPanelSlot* LogoSlot = Place(Root, LogoImage, FVector2D(0.5f, 0.2f), FVector2D(0.5f, 0.5f), FVector2D::ZeroVector);
		LogoSlot->SetAutoSize(false);
		LogoSlot->SetSize(CIAssets::TexSize(Logo) * 4.0f);
	}
	else
	{
		Place(Root, MakeText(FText::FromString(TEXT("COLD INFERNO")), 80, CIColors::Ice()), FVector2D(0.5f, 0.2f), FVector2D(0.5f, 0.5f), FVector2D::ZeroVector);
	}
	PressHint = nullptr;  // no tagline under the logo

	Buttons = WidgetTree->ConstructWidget<UVerticalBox>(UVerticalBox::StaticClass());
	Place(Root, Buttons, FVector2D(0.5f, 0.62f), FVector2D(0.5f, 0.5f), FVector2D::ZeroVector);

	UButton* NewGame = nullptr;
	UButton* ContinueButton = nullptr;
	UButton* LanguageButton = nullptr;
	UButton* DifficultyButton = nullptr;
	UButton* SettingsButton = nullptr;
	UButton* Quit = nullptr;
	UButton* EndlessButton = nullptr;
	UButton* ShowcaseButton = nullptr;
	UButton* CreditsButton = nullptr;
	const float W = 360.0f;
	const int32 F = 22;
	// The demo package has no campaign: play, difficulty, language, settings, credits and quit are all there is.
	const bool bDemoBuild = FCIRun::IsDemoBuild();
	USizeBox* EndlessBox = MakeButton(FText::GetEmpty(), EndlessButton, W, F);
	USizeBox* DifficultyBox = MakeButton(FText::GetEmpty(), DifficultyButton, W, F);
	USizeBox* LanguageBox = MakeButton(FText::GetEmpty(), LanguageButton, W, F);
	// "Devam et": the save slot played last, if it still exists.
	const int32 LastSlot = UCIGameSettings::Get()->LastSlot;
	const UCISaveSlot* Last = LastSlot >= 0 && LastSlot < UCISaveSlot::NumSlots ? UCISaveSlot::Load(LastSlot) : nullptr;
	if (Last && Last->bUsed && !bDemoBuild)
	{
		ContinueLabel = MakeText(FText::FromString(CILoc::Tr(TEXT("DEVAM ET")) + TEXT("  \u00B7  ") + CILoc::Printf(TEXT("B\u00D6L\u00DCM %d"), Last->Chapter)), 22, CIColors::Gold());
		USizeBox* ContinueBox = MakeButton(FText::GetEmpty(), ContinueButton, W, F);
		ContinueButton->SetContent(ContinueLabel);
		if (UVerticalBoxSlot* EntrySlot = Buttons->AddChildToVerticalBox(ContinueBox))
		{
			EntrySlot->SetHorizontalAlignment(HAlign_Center);
			EntrySlot->SetPadding(FMargin(0.0f, 5.0f));
		}
		ContinueButton->OnClicked.AddDynamic(this, &UCIMainMenuWidget::OnContinueClicked);
	}
	for (USizeBox* Entry : { MakeButton(FText::FromString(TEXT("YEN\u0130 OYUN")), NewGame, W, F),
		MakeButton(FText::FromString(bDemoBuild ? TEXT("OYNA") : TEXT("DEMO B\u00D6L\u00DCM\u00DC")), ShowcaseButton, W, F),
		EndlessBox,
		DifficultyBox,
		LanguageBox,
		MakeButton(FText::FromString(TEXT("AYARLAR")), SettingsButton, W, F),
		MakeButton(FText::FromString(TEXT("YAPIMCILAR")), CreditsButton, W, F),
		MakeButton(FText::FromString(TEXT("\u00C7IKI\u015E")), Quit, W, F) })
	{
		if (UVerticalBoxSlot* EntrySlot = Buttons->AddChildToVerticalBox(Entry))
		{
			EntrySlot->SetHorizontalAlignment(HAlign_Center);
			EntrySlot->SetPadding(FMargin(0.0f, 4.0f));
		}
		if (Entry == DifficultyBox)
		{
			// The hint line sits right under the difficulty button (InsertChildAt is editor-only).
			DifficultyHint = MakeText(FText::GetEmpty(), 16, CIColors::Dim(), false);
			if (UVerticalBoxSlot* HintSlot = Buttons->AddChildToVerticalBox(DifficultyHint))
			{
				HintSlot->SetHorizontalAlignment(HAlign_Center);
				HintSlot->SetPadding(FMargin(0.0f, 0.0f, 0.0f, 8.0f));
			}
		}
	}
	if (bDemoBuild)
	{
		NewGame->SetVisibility(ESlateVisibility::Collapsed);
		NewGame->GetParent()->SetVisibility(ESlateVisibility::Collapsed);
		EndlessBox->SetVisibility(ESlateVisibility::Collapsed);
	}
	NewGame->OnClicked.AddDynamic(this, &UCIMainMenuWidget::OnNewGameClicked);
	DifficultyButton->OnClicked.AddDynamic(this, &UCIMainMenuWidget::OnDifficultyClicked);
	LanguageButton->OnClicked.AddDynamic(this, &UCIMainMenuWidget::OnLanguageClicked);
	LanguageLabel = MakeText(FText::Format(CILoc::T(TEXT("D\u0130L: {0}")), CILoc::LanguageName(CILoc::Language())), F, CIColors::Ice());
	LanguageButton->SetContent(LanguageLabel);
	DifficultyLabel = MakeText(FText::GetEmpty(), F, CIColors::Ice());
	EndlessLabel = MakeText(FText::GetEmpty(), F, CIColors::Ice());
	EndlessButton->SetContent(EndlessLabel);
	EndlessButton->OnClicked.AddDynamic(this, &UCIMainMenuWidget::OnEndlessClicked);
	ShowcaseButton->OnClicked.AddDynamic(this, &UCIMainMenuWidget::OnShowcaseClicked);
	CreditsButton->OnClicked.AddDynamic(this, &UCIMainMenuWidget::OnCreditsClicked);
	DifficultyButton->SetContent(DifficultyLabel);
	RefreshDifficulty();

	// Leaderboard
	UBorder* Board = WidgetTree->ConstructWidget<UBorder>(UBorder::StaticClass());
	Board->SetBrush(CIBrush::Box(TEXT("Frame"), 8.0f, CIColors::Panel()));
	Board->SetPadding(FMargin(24.0f, 16.0f));
	Place(Root, Board, FVector2D(1.0f, 0.62f), FVector2D(1.0f, 0.5f), FVector2D(-40.0f, 0.0f));
	BoardPanel = bDemoBuild ? nullptr : Board;
	if (bDemoBuild)
	{
		Board->SetVisibility(ESlateVisibility::Collapsed);   // no records in the demo
	}

	// First start of the game: only the title and "click to start"; the menu comes after a click or a key.
	bWaitingStart = !bTitleDone;
	StartPrompt = MakeText(FText::FromString(TEXT("BA\u015ELAMAK \u0130\u00C7\u0130N TIKLA")), 30, CIColors::Ice());
	StartPrompt->SetVisibility(bWaitingStart ? ESlateVisibility::HitTestInvisible : ESlateVisibility::Collapsed);
	Place(Root, StartPrompt, FVector2D(0.5f, 0.66f), FVector2D(0.5f, 0.5f), FVector2D::ZeroVector);
	if (bWaitingStart)
	{
		Buttons->SetVisibility(ESlateVisibility::Collapsed);
		Board->SetVisibility(ESlateVisibility::Collapsed);
		UBorder* Catcher = WidgetTree->ConstructWidget<UBorder>(UBorder::StaticClass());
		Catcher->SetBrushColor(FLinearColor(0.0f, 0.0f, 0.0f, 0.0f));
		Catcher->SetVisibility(ESlateVisibility::Visible);
		Fill(Root, Catcher);
		StartCatcher = Catcher;
	}
	UVerticalBox* BoardBox = WidgetTree->ConstructWidget<UVerticalBox>(UVerticalBox::StaticClass());
	Board->SetContent(BoardBox);
	BoardBox->AddChildToVerticalBox(MakeText(FText::FromString(TEXT("EN \u0130Y\u0130 S\u00DCRELER")), 22, CIColors::Gold()));
	const UCIScores* Scores = UCIScores::Load();
	if (!Scores || Scores->Entries.Num() == 0)
	{
		BoardBox->AddChildToVerticalBox(MakeText(FText::FromString(TEXT("Hen\u00FCz kay\u0131t yok.\nKaleyi fethet!")), 16, CIColors::Dim(), false));
	}
	else
	{
		for (int32 i = 0; i < Scores->Entries.Num(); ++i)
		{
			const FCIScoreEntry& E = Scores->Entries[i];
			const FString Line = CILoc::Printf(TEXT("%d.  %s   %s   %-6s  Le\u015F:%d  Gizli:%d/%d"), i + 1, *UCIScores::FormatTime(E.Seconds),
				*FString::ChrN(E.Stars, TEXT('*')).RightPad(3), *UCIGameSettings::DifficultyName(E.Difficulty).ToString(), E.Kills, E.Secrets, E.SecretsTotal);
			if (UVerticalBoxSlot* LineSlot = BoardBox->AddChildToVerticalBox(MakeText(FText::FromString(Line), 16, i == 0 ? CIColors::Ice() : CIColors::Cyan(), false)))
			{
				LineSlot->SetPadding(FMargin(0.0f, 4.0f, 0.0f, 0.0f));
			}
		}
	}
	SettingsButton->OnClicked.AddDynamic(this, &UCIMainMenuWidget::OnSettingsClicked);
	Quit->OnClicked.AddDynamic(this, &UCIMainMenuWidget::OnQuitClicked);

	Place(Root, MakeText(FText::FromString(bDemoBuild ? TEXT(CI_VERSION "  \u00B7  DEMO") : TEXT(CI_VERSION)), 16, CIColors::Dim(), false),
		FVector2D(0.5f, 1.0f), FVector2D(0.5f, 1.0f), FVector2D(0.0f, -20.0f));

	FadeIn = WidgetTree->ConstructWidget<UBorder>(UBorder::StaticClass());
	FadeIn->SetBrushColor(FLinearColor(0.0f, 0.0f, 0.0f, 1.0f));
	FadeIn->SetVisibility(ESlateVisibility::HitTestInvisible);
	Fill(Root, FadeIn);
}

void UCIMainMenuWidget::OnNewGameClicked()
{
	PlayClickSound();
	if (!SlotsScreen)
	{
		SlotsScreen = CreateWidget<UCISlotsWidget>(GetOwningPlayer(), UCISlotsWidget::StaticClass());
		if (!SlotsScreen)
		{
			return;
		}
		SlotsScreen->OnClosed.BindUObject(this, &UCIMainMenuWidget::OnSlotsClosed);
	}
	Buttons->SetVisibility(ESlateVisibility::Collapsed);
	if (BoardPanel) { BoardPanel->SetVisibility(ESlateVisibility::Collapsed); }
	SlotsScreen->AddToViewport(20);
	SlotsScreen->SetKeyboardFocus();
}

void UCIMainMenuWidget::OnSlotsClosed()
{
	Buttons->SetVisibility(ESlateVisibility::Visible);
	if (BoardPanel) { BoardPanel->SetVisibility(ESlateVisibility::Visible); }
	SlotsScreen = nullptr;  // rebuilt next time so the cards are current
	SetKeyboardFocus();
}

void UCIMainMenuWidget::OnContinueClicked()
{
	PlayClickSound();
	UCISlotsWidget::PlaySlot(this, UCIGameSettings::Get()->LastSlot, 0);
}

void UCIMainMenuWidget::OnEndlessClicked()
{
	PlayClickSound();
	FCIRun::StartEndless(this);
}

void UCIMainMenuWidget::OnShowcaseClicked()
{
	PlayClickSound();
	FCIRun::StartShowcase(this);
}

void UCIMainMenuWidget::OnCreditsClicked()
{
	PlayClickSound();
	Credits = CreateWidget<UCICreditsWidget>(GetOwningPlayer(), UCICreditsWidget::StaticClass());
	if (Credits)
	{
		Credits->OnClosed.BindUObject(this, &UCIMainMenuWidget::OnCreditsClosed);
		Buttons->SetVisibility(ESlateVisibility::Collapsed);
		if (BoardPanel) { BoardPanel->SetVisibility(ESlateVisibility::Collapsed); }
		Credits->AddToViewport(20);
		Credits->SetKeyboardFocus();
	}
}

void UCIMainMenuWidget::OnCreditsClosed()
{
	Credits = nullptr;
	Buttons->SetVisibility(ESlateVisibility::Visible);
	if (BoardPanel) { BoardPanel->SetVisibility(ESlateVisibility::Visible); }
	SetKeyboardFocus();
}

void UCIMainMenuWidget::TourOpen(int32 Step)
{
	if (Step == 0) { PressStart(); }
	else if (Step == 1) { OnSettingsClicked(); Settings->ShowTab(0); }
	else if (Step <= 5) { Settings->ShowTab(Step - 1); }
	else if (Step == 6) { Settings->Close(); if (!FCIRun::IsDemoBuild()) { OnNewGameClicked(); } }
	else if (Step == 7) { if (SlotsScreen) { SlotsScreen->RemoveFromParent(); OnSlotsClosed(); } OnCreditsClicked(); }
}

void UCIMainMenuWidget::OnLanguageClicked()
{
	// The language is picked from the list on the settings' DIL tab.
	OnSettingsClicked();
	if (Settings)
	{
		Settings->ShowTab(4);
	}
}

void UCIMainMenuWidget::OnSettingsClicked()
{
	PlayClickSound();
	if (!Settings)
	{
		Settings = CreateWidget<UCISettingsWidget>(GetOwningPlayer(), UCISettingsWidget::StaticClass());
		if (!Settings)
		{
			return;
		}
		Settings->OnClosed.BindUObject(this, &UCIMainMenuWidget::OnSettingsClosed);
	}
	Buttons->SetVisibility(ESlateVisibility::Collapsed);
	Settings->AddToViewport(20);
	Settings->SetKeyboardFocus();
}

void UCIMainMenuWidget::OnSettingsClosed()
{
	if (Buttons)
	{
		Buttons->SetVisibility(ESlateVisibility::Visible);
	}
	SetKeyboardFocus();
}

void UCIMainMenuWidget::OnQuitClicked()
{
	UKismetSystemLibrary::QuitGame(this, GetOwningPlayer(), EQuitPreference::Quit, false);
}

void UCIMainMenuWidget::OnDifficultyClicked()
{
	PlayClickSound();
	UCIGameSettings* GameSettings = UCIGameSettings::Get();
	GameSettings->Difficulty = (GameSettings->Difficulty + 1) % 3;
	GameSettings->Save();
	RefreshDifficulty();
}

void UCIMainMenuWidget::RefreshDifficulty()
{
	const int32 Level = UCIGameSettings::Get()->Difficulty;
	if (EndlessLabel)
	{
		const int32 Best = UCIGameSettings::Get()->BestEndlessWave();
		EndlessLabel->SetText(FText::FromString(CILoc::Tr(TEXT("SONSUZ ARENA")) + (Best > 0 ? TEXT("  \u00B7  ") + CILoc::Printf(TEXT("EN \u0130Y\u0130 %d"), Best) : FString())));
	}
	if (DifficultyLabel)
	{
		DifficultyLabel->SetText(FText::Format(CILoc::T(TEXT("ZORLUK: {0}")), UCIGameSettings::DifficultyName(Level)));
	}
	if (DifficultyHint)
	{
		static const TCHAR* Hints[] = {
			TEXT("D\u00FC\u015Fmanlar daha az vurur, ikmal bol."),
			TEXT("Dengeli: tasarland\u0131\u011F\u0131 gibi."),
			TEXT("D\u00FC\u015Fmanlar sert ve dayan\u0131kl\u0131, ikmal k\u0131t.") };
		DifficultyHint->SetText(CILoc::T(Hints[FMath::Clamp(Level, 0, 2)]));
	}
}

void UCIMainMenuWidget::NativeTick(const FGeometry& MyGeometry, float InDeltaTime)
{
	Super::NativeTick(MyGeometry, InDeltaTime);
	Time += InDeltaTime;
	const FVector2D Size = MyGeometry.GetLocalSize();
	if (Size.X < 1.0f)
	{
		return;
	}

	// Mouse parallax, eased.
	FVector2D Mouse = FVector2D::ZeroVector;
	if (FSlateApplication::IsInitialized())
	{
		const FVector2D Local = MyGeometry.AbsoluteToLocal(FSlateApplication::Get().GetCursorPos());
		Mouse = FVector2D(FMath::Clamp(Local.X / Size.X, 0.0f, 1.0f) - 0.5f, FMath::Clamp(Local.Y / Size.Y, 0.0f, 1.0f) - 0.5f);
	}
	Smoothed = FMath::Vector2DInterpTo(Smoothed, Mouse, InDeltaTime, 2.5f);
	for (const FLayer& L : Layers)
	{
		if (!L.Image)
		{
			continue;
		}
		const float DriftX = L.Drift != 0.0f ? FMath::Sin(Time * 0.05f * L.Drift) * 40.0f : 0.0f;
		L.Image->SetRenderTranslation(FVector2D(-Smoothed.X * 90.0f * L.Parallax + DriftX, -Smoothed.Y * 50.0f * L.Parallax));
	}
	if (AuroraLayer)
	{
		AuroraLayer->SetRenderOpacity(0.55f + 0.35f * FMath::Sin(Time * 0.4f) * FMath::Sin(Time * 0.23f + 1.0f));
	}
	if (MoonImage)
	{
		const float Glow = 0.9f + 0.1f * FMath::Sin(Time * 0.8f);
		MoonImage->SetColorAndOpacity(FLinearColor(Glow, Glow, 1.0f, 1.0f));
	}
	if (WindowsLayer)
	{
		// Candle-lit windows: two flicker rhythms and the odd dip.
		const float F = 0.75f + 0.15f * FMath::Sin(Time * 9.0f) + 0.1f * FMath::Sin(Time * 23.0f + 2.0f) - (FMath::Frac(Time * 0.37f) < 0.05f ? 0.35f : 0.0f);
		WindowsLayer->SetRenderOpacity(FMath::Clamp(F, 0.2f, 1.0f));
	}
	for (int32 i = 0; i < Stars.Num(); ++i)
	{
		const float Tw = 0.35f + 0.65f * FMath::Abs(FMath::Sin(Time * (0.6f + (i % 7) * 0.27f) + i * 1.7f));
		Stars[i]->SetRenderOpacity(Tw);
		Stars[i]->SetRenderTranslation(-Smoothed * FVector2D(9.0f, 5.0f));
	}
	for (int32 i = 0; i < Flakes.Num(); ++i)
	{
		FVector4& F = FlakeState[i];
		F.Y += F.Z * InDeltaTime;
		F.X += (0.012f + 0.01f * FMath::Sin(Time * 0.7f + F.W)) * InDeltaTime;
		if (F.Y > 1.05f) { F.Y -= 1.1f; F.X = FMath::FRand(); }
		if (F.X > 1.02f) { F.X -= 1.04f; }
		const float Sway = FMath::Sin(Time * 1.6f + F.W) * 10.0f;
		if (UCanvasPanelSlot* FlakeSlot = Cast<UCanvasPanelSlot>(Flakes[i]->Slot))
		{
			FlakeSlot->SetPosition(FVector2D(F.X * Size.X + Sway - Smoothed.X * 70.0f, F.Y * Size.Y));
		}
	}

	// Intro: fade from black, logo drops in, then the menu appears.
	if (FadeIn)
	{
		const float A = FMath::Clamp(1.0f - Time / 1.4f, 0.0f, 1.0f);
		FadeIn->SetBrushColor(FLinearColor(0.0f, 0.0f, 0.0f, A * A));
		if (A <= 0.0f)
		{
			FadeIn->SetVisibility(ESlateVisibility::Collapsed);
		}
	}
	if (LogoImage)
	{
		const float In = FMath::Clamp((Time - 0.5f) / 1.2f, 0.0f, 1.0f);
		const float Ease = 1.0f - FMath::Pow(1.0f - In, 3.0f);
		const float Bob = FMath::Sin(Time * 1.3f) * 5.0f;
		LogoImage->SetRenderTranslation(FVector2D(-Smoothed.X * 20.0f, (1.0f - Ease) * -80.0f + Bob));
		LogoImage->SetRenderOpacity(Ease);
		const float Shine = 0.85f + 0.15f * FMath::Sin(Time * 2.2f);
		LogoImage->SetColorAndOpacity(FLinearColor(Shine, 0.95f + 0.05f * Shine, 1.0f, 1.0f));
	}
	if (StartPrompt && bWaitingStart)
	{
		const float In = FMath::Clamp((Time - 1.6f) / 0.8f, 0.0f, 1.0f);
		StartPrompt->SetRenderOpacity(In * (0.45f + 0.55f * FMath::Abs(FMath::Sin(Time * 2.2f))));
	}
	const float MenuIn = FMath::Clamp((Time - MenuShownTime - 1.5f) / 0.8f, 0.0f, 1.0f);
	if (Buttons && (!Settings || !Settings->IsInViewport()))
	{
		Buttons->SetRenderOpacity(MenuIn);
		Buttons->SetRenderTranslation(FVector2D(0.0f, (1.0f - MenuIn) * 30.0f));
	}
	if (BoardPanel)
	{
		BoardPanel->SetRenderOpacity(FMath::Clamp((Time - MenuShownTime - 2.0f) / 0.8f, 0.0f, 1.0f));
	}
	if (PressHint)
	{
		PressHint->SetRenderOpacity(FMath::Clamp((Time - 1.0f) / 1.0f, 0.0f, 1.0f) * (0.6f + 0.4f * FMath::Sin(Time * 1.5f)));
	}
}
