#include "UI/CIMainMenuWidget.h"
#include "CIScores.h"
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

void UCIMainMenuWidget::NativeOnInitialized()
{
	Super::NativeOnInitialized();
	SetIsFocusable(true);
}

void UCIMainMenuWidget::BuildWidget(UCanvasPanel* Root)
{
	if (UTexture2D* Background = CIAssets::Texture(TEXT("UI"), TEXT("T_MenuBG")))
	{
		UImage* BackgroundImage = WidgetTree->ConstructWidget<UImage>(UImage::StaticClass());
		BackgroundImage->SetBrushFromTexture(Background, false);
		Fill(Root, BackgroundImage);
	}
	UBorder* Shade = WidgetTree->ConstructWidget<UBorder>(UBorder::StaticClass());
	Shade->SetBrushColor(FLinearColor(0.0f, 0.0f, 0.03f, 0.35f));
	Fill(Root, Shade);

	if (UTexture2D* Logo = CIAssets::Texture(TEXT("UI"), TEXT("T_Logo")))
	{
		UImage* LogoImage = WidgetTree->ConstructWidget<UImage>(UImage::StaticClass());
		LogoImage->SetBrushFromTexture(Logo, false);
		UCanvasPanelSlot* LogoSlot = Place(Root, LogoImage, FVector2D(0.5f, 0.2f), FVector2D(0.5f, 0.5f), FVector2D::ZeroVector);
		LogoSlot->SetAutoSize(false);
		LogoSlot->SetSize(FVector2D(Logo->GetSizeX() * 4.0f, Logo->GetSizeY() * 4.0f));
	}
	else
	{
		Place(Root, MakeText(FText::FromString(TEXT("COLD INFERNO")), 80, CIColors::Ice()), FVector2D(0.5f, 0.2f), FVector2D(0.5f, 0.5f), FVector2D::ZeroVector);
	}

	Buttons = WidgetTree->ConstructWidget<UVerticalBox>(UVerticalBox::StaticClass());
	Place(Root, Buttons, FVector2D(0.5f, 0.62f), FVector2D(0.5f, 0.5f), FVector2D::ZeroVector);

	UButton* NewGame = nullptr;
	UButton* DifficultyButton = nullptr;
	UButton* SettingsButton = nullptr;
	UButton* Quit = nullptr;
	USizeBox* DifficultyBox = MakeButton(FText::GetEmpty(), DifficultyButton);
	for (USizeBox* Entry : { MakeButton(FText::FromString(TEXT("YEN\u0130 OYUN")), NewGame),
		DifficultyBox,
		MakeButton(FText::FromString(TEXT("AYARLAR")), SettingsButton),
		MakeButton(FText::FromString(TEXT("\u00C7IKI\u015E")), Quit) })
	{
		if (UVerticalBoxSlot* EntrySlot = Buttons->AddChildToVerticalBox(Entry))
		{
			EntrySlot->SetHorizontalAlignment(HAlign_Center);
			EntrySlot->SetPadding(FMargin(0.0f, 8.0f));
		}
	}
	NewGame->OnClicked.AddDynamic(this, &UCIMainMenuWidget::OnNewGameClicked);
	DifficultyButton->OnClicked.AddDynamic(this, &UCIMainMenuWidget::OnDifficultyClicked);
	DifficultyLabel = MakeText(FText::GetEmpty(), 26, CIColors::Ice());
	DifficultyButton->SetContent(DifficultyLabel);
	DifficultyHint = MakeText(FText::GetEmpty(), 16, CIColors::Dim(), false);
	Buttons->InsertChildAt(2, DifficultyHint);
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
			const FString Line = FString::Printf(TEXT("%d.  %s   %s   %-6s  Le\u015F:%d  Gizli:%d/%d"), i + 1, *UCIScores::FormatTime(E.Seconds),
				*FString::ChrN(E.Stars, TEXT('*')).RightPad(3), *UCIGameSettings::DifficultyName(E.Difficulty).ToString(), E.Kills, E.Secrets, E.SecretsTotal);
			if (UVerticalBoxSlot* LineSlot = BoardBox->AddChildToVerticalBox(MakeText(FText::FromString(Line), 16, i == 0 ? CIColors::Ice() : CIColors::Cyan(), false)))
			{
				LineSlot->SetPadding(FMargin(0.0f, 4.0f, 0.0f, 0.0f));
			}
		}
	}
	SettingsButton->OnClicked.AddDynamic(this, &UCIMainMenuWidget::OnSettingsClicked);
	Quit->OnClicked.AddDynamic(this, &UCIMainMenuWidget::OnQuitClicked);

	Place(Root, MakeText(FText::FromString(TEXT("Buzlu \u00C7ukur  \u00B7  Kale Salonu  \u00B7  \u0130\u00E7 Kule  \u00B7  v0.8")), 16, CIColors::Dim(), false),
		FVector2D(0.5f, 1.0f), FVector2D(0.5f, 1.0f), FVector2D(0.0f, -20.0f));
}

void UCIMainMenuWidget::OnNewGameClicked()
{
	PlayClickSound();
	UGameplayStatics::OpenLevel(this, FName(*GameMap));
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
		DifficultyLabel->SetText(FText::Format(FText::FromString(TEXT("ZORLUK: {0}")), UCIGameSettings::DifficultyName(Level)));
	}
	if (DifficultyHint)
	{
		static const TCHAR* Hints[] = {
			TEXT("D\u00FC\u015Fmanlar daha az vurur, ikmal bol."),
			TEXT("Dengeli: tasarland\u0131\u011F\u0131 gibi."),
			TEXT("D\u00FC\u015Fmanlar sert ve dayan\u0131kl\u0131, ikmal k\u0131t.") };
		DifficultyHint->SetText(FText::FromString(Hints[FMath::Clamp(Level, 0, 2)]));
	}
}
