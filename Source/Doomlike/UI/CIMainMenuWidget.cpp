#include "UI/CIMainMenuWidget.h"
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
	UButton* SettingsButton = nullptr;
	UButton* Quit = nullptr;
	for (USizeBox* Entry : { MakeButton(FText::FromString(TEXT("YEN\u0130 OYUN")), NewGame),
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
	SettingsButton->OnClicked.AddDynamic(this, &UCIMainMenuWidget::OnSettingsClicked);
	Quit->OnClicked.AddDynamic(this, &UCIMainMenuWidget::OnQuitClicked);

	Place(Root, MakeText(FText::FromString(TEXT("Arena: Buzlu \u00C7ukur  \u00B7  v0.2")), 16, CIColors::Dim(), false),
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
