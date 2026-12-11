#include "UI/CIMainMenuWidget.h"
#include "CILoc.h"
#include "CIScores.h"
#include "CIRun.h"
#include "Components/UniformGridPanel.h"
#include "Components/UniformGridSlot.h"
#include "CIGameSettings.h"
#include "CIAssets.h"
#include "UI/CISettingsWidget.h"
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
		LogoSlot->SetSize(FVector2D(Logo->GetSizeX() * 4.0f, Logo->GetSizeY() * 4.0f));
	}
	else
	{
		Place(Root, MakeText(FText::FromString(TEXT("COLD INFERNO")), 80, CIColors::Ice()), FVector2D(0.5f, 0.2f), FVector2D(0.5f, 0.5f), FVector2D::ZeroVector);
	}
	PressHint = MakeText(FText::FromString(TEXT("Kalenin karl\u0131 surlar\u0131nda buz cehennemi bekliyor...")), 18, CIColors::Ice(), false);
	PressHint->SetVisibility(ESlateVisibility::HitTestInvisible);
	Place(Root, PressHint, FVector2D(0.5f, 0.33f), FVector2D(0.5f, 0.5f), FVector2D::ZeroVector);

	Buttons = WidgetTree->ConstructWidget<UVerticalBox>(UVerticalBox::StaticClass());
	Place(Root, Buttons, FVector2D(0.5f, 0.62f), FVector2D(0.5f, 0.5f), FVector2D::ZeroVector);

	UButton* NewGame = nullptr;
	UButton* ChaptersButton = nullptr;
	UButton* LanguageButton = nullptr;
	UButton* DifficultyButton = nullptr;
	UButton* SettingsButton = nullptr;
	UButton* Quit = nullptr;
	USizeBox* DifficultyBox = MakeButton(FText::GetEmpty(), DifficultyButton);
	USizeBox* LanguageBox = MakeButton(FText::GetEmpty(), LanguageButton);
	for (USizeBox* Entry : { MakeButton(FText::FromString(TEXT("YEN\u0130 OYUN")), NewGame),
		MakeButton(FText::FromString(TEXT("B\u00D6L\u00DCM SE\u00C7")), ChaptersButton),
		DifficultyBox,
		LanguageBox,
		MakeButton(FText::FromString(TEXT("AYARLAR")), SettingsButton),
		MakeButton(FText::FromString(TEXT("\u00C7IKI\u015E")), Quit) })
	{
		if (UVerticalBoxSlot* EntrySlot = Buttons->AddChildToVerticalBox(Entry))
		{
			EntrySlot->SetHorizontalAlignment(HAlign_Center);
			EntrySlot->SetPadding(FMargin(0.0f, 5.0f));
		}
	}
	NewGame->OnClicked.AddDynamic(this, &UCIMainMenuWidget::OnNewGameClicked);
	DifficultyButton->OnClicked.AddDynamic(this, &UCIMainMenuWidget::OnDifficultyClicked);
	ChaptersButton->OnClicked.AddDynamic(this, &UCIMainMenuWidget::OnChaptersClicked);
	LanguageButton->OnClicked.AddDynamic(this, &UCIMainMenuWidget::OnLanguageClicked);
	LanguageLabel = MakeText(FText::Format(CILoc::T(TEXT("D\u0130L: {0}")), CILoc::LanguageName(CILoc::Language())), 26, CIColors::Ice());
	LanguageButton->SetContent(LanguageLabel);
	DifficultyLabel = MakeText(FText::GetEmpty(), 26, CIColors::Ice());
	DifficultyButton->SetContent(DifficultyLabel);
	DifficultyHint = MakeText(FText::GetEmpty(), 16, CIColors::Dim(), false);
	Buttons->InsertChildAt(3, DifficultyHint);
	if (UVerticalBoxSlot* HintSlot = Cast<UVerticalBoxSlot>(DifficultyHint->Slot))
	{
		HintSlot->SetHorizontalAlignment(HAlign_Center);
		HintSlot->SetPadding(FMargin(0.0f, 0.0f, 0.0f, 8.0f));
	}
	RefreshDifficulty();

	// Leaderboard
	UBorder* Board = WidgetTree->ConstructWidget<UBorder>(UBorder::StaticClass());
	Board->SetBrushColor(CIColors::Panel());
	Board->SetPadding(FMargin(24.0f, 16.0f));
	Place(Root, Board, FVector2D(1.0f, 0.62f), FVector2D(1.0f, 0.5f), FVector2D(-40.0f, 0.0f));
	BoardPanel = Board;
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

	Place(Root, MakeText(FText::FromString(TEXT("10 b\u00F6l\u00FCm  \u00B7  4 boss  \u00B7  3 yetenek  \u00B7  v0.9")), 16, CIColors::Dim(), false),
		FVector2D(0.5f, 1.0f), FVector2D(0.5f, 1.0f), FVector2D(0.0f, -20.0f));

	BuildChapterPanel(Root);

	FadeIn = WidgetTree->ConstructWidget<UBorder>(UBorder::StaticClass());
	FadeIn->SetBrushColor(FLinearColor(0.0f, 0.0f, 0.0f, 1.0f));
	FadeIn->SetVisibility(ESlateVisibility::HitTestInvisible);
	Fill(Root, FadeIn);
}

void UCIMainMenuWidget::OnNewGameClicked()
{
	PlayClickSound();
	UGameplayStatics::OpenLevel(this, FName(*GameMap));
}

void UCIMainMenuWidget::BuildChapterPanel(UCanvasPanel* Root)
{
	UBorder* Panel = WidgetTree->ConstructWidget<UBorder>(UBorder::StaticClass());
	Panel->SetBrushColor(CIColors::Panel());
	Panel->SetPadding(FMargin(36.0f, 24.0f));
	Place(Root, Panel, FVector2D(0.5f, 0.6f), FVector2D(0.5f, 0.5f), FVector2D::ZeroVector);
	UVerticalBox* Box = WidgetTree->ConstructWidget<UVerticalBox>(UVerticalBox::StaticClass());
	Panel->SetContent(Box);
	if (UVerticalBoxSlot* S = Box->AddChildToVerticalBox(MakeText(FText::FromString(TEXT("B\u00D6L\u00DCMLER")), 34, CIColors::Cyan())))
	{
		S->SetHorizontalAlignment(HAlign_Center);
	}
	if (UVerticalBoxSlot* S = Box->AddChildToVerticalBox(MakeText(FText::FromString(TEXT("Bir b\u00F6l\u00FCm se\u00E7. Silahlar ve yetenekler o noktaya g\u00F6re verilir.")), 16, CIColors::Dim(), false)))
	{
		S->SetHorizontalAlignment(HAlign_Center);
		S->SetPadding(FMargin(0.0f, 4.0f, 0.0f, 14.0f));
	}
	UUniformGridPanel* Grid = WidgetTree->ConstructWidget<UUniformGridPanel>(UUniformGridPanel::StaticClass());
	Grid->SetSlotPadding(FMargin(8.0f, 5.0f));
	Box->AddChildToVerticalBox(Grid);
	static const FName Handlers[] = { GET_FUNCTION_NAME_CHECKED(UCIMainMenuWidget, OnChapter1), GET_FUNCTION_NAME_CHECKED(UCIMainMenuWidget, OnChapter2),
		GET_FUNCTION_NAME_CHECKED(UCIMainMenuWidget, OnChapter3), GET_FUNCTION_NAME_CHECKED(UCIMainMenuWidget, OnChapter4),
		GET_FUNCTION_NAME_CHECKED(UCIMainMenuWidget, OnChapter5), GET_FUNCTION_NAME_CHECKED(UCIMainMenuWidget, OnChapter6),
		GET_FUNCTION_NAME_CHECKED(UCIMainMenuWidget, OnChapter7), GET_FUNCTION_NAME_CHECKED(UCIMainMenuWidget, OnChapter8),
		GET_FUNCTION_NAME_CHECKED(UCIMainMenuWidget, OnChapter9), GET_FUNCTION_NAME_CHECKED(UCIMainMenuWidget, OnChapter10) };
	for (int32 i = 0; i < FCIRun::NumChapters; ++i)
	{
		UButton* Button = nullptr;
		USizeBox* Entry = MakeButton(FText::FromString(FCIRun::ChapterName(i + 1)), Button, 420.0f, 20);
		FScriptDelegate Delegate;
		Delegate.BindUFunction(this, Handlers[i]);
		Button->OnClicked.Add(Delegate);
		Grid->AddChildToUniformGrid(Entry, i % 5, i / 5);
	}
	UButton* Back = nullptr;
	if (UVerticalBoxSlot* S = Box->AddChildToVerticalBox(MakeButton(FText::FromString(TEXT("GER\u0130")), Back, 260.0f, 24)))
	{
		S->SetHorizontalAlignment(HAlign_Center);
		S->SetPadding(FMargin(0.0f, 16.0f, 0.0f, 0.0f));
	}
	Back->OnClicked.AddDynamic(this, &UCIMainMenuWidget::OnChaptersBack);
	Panel->SetVisibility(ESlateVisibility::Collapsed);
	ChapterPanel = Panel;
}

void UCIMainMenuWidget::OnChaptersClicked()
{
	PlayClickSound();
	Buttons->SetVisibility(ESlateVisibility::Collapsed);
	if (BoardPanel) { BoardPanel->SetVisibility(ESlateVisibility::Collapsed); }
	ChapterPanel->SetVisibility(ESlateVisibility::Visible);
}

void UCIMainMenuWidget::OnChaptersBack()
{
	PlayClickSound();
	ChapterPanel->SetVisibility(ESlateVisibility::Collapsed);
	Buttons->SetVisibility(ESlateVisibility::Visible);
	if (BoardPanel) { BoardPanel->SetVisibility(ESlateVisibility::Visible); }
	SetKeyboardFocus();
}

void UCIMainMenuWidget::StartChapter(int32 Chapter)
{
	PlayClickSound();
	FCIRun::StartChapter(this, Chapter);
}

void UCIMainMenuWidget::OnLanguageClicked()
{
	PlayClickSound();
	UCIGameSettings* GameSettings = UCIGameSettings::Get();
	GameSettings->Language = (GameSettings->Language + 1) % CILoc::NumLanguages;
	GameSettings->Save();
	// Every label is built in the language of the moment: rebuild the menu by reopening its level.
	UGameplayStatics::OpenLevel(this, FName(*UGameplayStatics::GetCurrentLevelName(this, true)));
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
	const float MenuIn = FMath::Clamp((Time - 1.5f) / 0.8f, 0.0f, 1.0f);
	if (Buttons && (!Settings || !Settings->IsInViewport()))
	{
		Buttons->SetRenderOpacity(MenuIn);
		Buttons->SetRenderTranslation(FVector2D(0.0f, (1.0f - MenuIn) * 30.0f));
	}
	if (BoardPanel)
	{
		BoardPanel->SetRenderOpacity(FMath::Clamp((Time - 2.0f) / 0.8f, 0.0f, 1.0f));
	}
	if (PressHint)
	{
		PressHint->SetRenderOpacity(FMath::Clamp((Time - 1.0f) / 1.0f, 0.0f, 1.0f) * (0.6f + 0.4f * FMath::Sin(Time * 1.5f)));
	}
}
