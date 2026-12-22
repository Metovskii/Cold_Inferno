#include "UI/CIHUDWidget.h"
#include "CILoc.h"
#include "CIPlayerController.h"
#include "CIGameSettings.h"
#include "Misc/App.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "CIAssets.h"
#include "CIHealthComponent.h"
#include "CIWeaponComponent.h"
#include "Blueprint/WidgetTree.h"
#include "Components/Border.h"
#include "Components/CanvasPanel.h"
#include "Components/CanvasPanelSlot.h"
#include "Components/HorizontalBox.h"
#include "Components/HorizontalBoxSlot.h"
#include "Components/Image.h"
#include "Components/TextBlock.h"
#include "Components/SizeBox.h"
#include "Components/ProgressBar.h"
#include "CIBoss.h"
#include "CIAbilityComponent.h"
#include "CIRun.h"
#include "CIProgress.h"
#include "Components/VerticalBox.h"
#include "Components/VerticalBoxSlot.h"
#include "Engine/Texture2D.h"
#include "Engine/World.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"

void UCIHUDWidget::BuildWidget(UCanvasPanel* Root)
{
	// Red flash when hurt (drawn under everything else).
	DamageFlash = WidgetTree->ConstructWidget<UBorder>(UBorder::StaticClass());
	DamageFlash->SetBrushColor(FLinearColor(0.8f, 0.0f, 0.0f, 0.0f));
	DamageFlash->SetVisibility(ESlateVisibility::HitTestInvisible);
	Fill(Root, DamageFlash);

	// Weapon sprite, bottom centre; size and bob are set every tick.
	WeaponImage = WidgetTree->ConstructWidget<UImage>(UImage::StaticClass());
	WeaponImage->SetVisibility(ESlateVisibility::HitTestInvisible);
	WeaponSlot = Root->AddChildToCanvas(WeaponImage);
	WeaponSlot->SetAnchors(FAnchors(0.5f, 1.0f));
	WeaponSlot->SetAlignment(FVector2D(0.5f, 1.0f));
	WeaponSlot->SetAutoSize(false);
	WeaponSlot->SetSize(FVector2D(1.0f, 1.0f));

	Crosshair = WidgetTree->ConstructWidget<UImage>(UImage::StaticClass());
	Crosshair->SetVisibility(ESlateVisibility::HitTestInvisible);
	if (UTexture2D* Tex = CIAssets::Texture(TEXT("UI"), TEXT("T_Crosshair")))
	{
		Crosshair->SetBrushFromTexture(Tex, false);
	}
	UCanvasPanelSlot* CrossSlot = Place(Root, Crosshair, FVector2D(0.5f, 0.5f), FVector2D(0.5f, 0.5f), FVector2D::ZeroVector);
	CrossSlot->SetAutoSize(false);
	CrossSlot->SetSize(FVector2D(27.0f, 27.0f));

	HealthText = MakeText(FText::GetEmpty(), 34, CIColors::Ice());
	Place(Root, HealthText, FVector2D(0.0f, 1.0f), FVector2D(0.0f, 1.0f), FVector2D(32.0f, -24.0f));

	ArmorText = MakeText(FText::GetEmpty(), 34, CIColors::Cyan());
	Place(Root, ArmorText, FVector2D(0.0f, 1.0f), FVector2D(0.0f, 1.0f), FVector2D(300.0f, -24.0f));

	AmmoText = MakeText(FText::GetEmpty(), 34, CIColors::Gold());
	Place(Root, AmmoText, FVector2D(1.0f, 1.0f), FVector2D(1.0f, 1.0f), FVector2D(-32.0f, -24.0f));

	WeaponNameText = MakeText(FText::GetEmpty(), 18, CIColors::Ice(), false);
	Place(Root, WeaponNameText, FVector2D(1.0f, 1.0f), FVector2D(1.0f, 1.0f), FVector2D(-32.0f, -76.0f));

	UHorizontalBox* Slots = WidgetTree->ConstructWidget<UHorizontalBox>(UHorizontalBox::StaticClass());
	for (int32 i = 0; i < 5; ++i)
	{
		UTextBlock* SlotText = MakeText(FText::AsNumber(i + 1), 22, CIColors::Dim());
		if (UHorizontalBoxSlot* BoxSlot = Slots->AddChildToHorizontalBox(SlotText))
		{
			BoxSlot->SetPadding(FMargin(8.0f, 0.0f));
		}
		SlotTexts.Add(SlotText);
	}
	Place(Root, Slots, FVector2D(1.0f, 1.0f), FVector2D(1.0f, 1.0f), FVector2D(-32.0f, -108.0f));

	MessageText = MakeText(FText::GetEmpty(), 22, CIColors::Ice());
	MessageText->SetJustification(ETextJustify::Center);
	Place(Root, MessageText, FVector2D(0.5f, 0.0f), FVector2D(0.5f, 0.0f), FVector2D(0.0f, 60.0f));

	SecretText = MakeText(FText::GetEmpty(), 18, CIColors::Gold(), false);
	Place(Root, SecretText, FVector2D(1.0f, 0.0f), FVector2D(1.0f, 0.0f), FVector2D(-28.0f, 22.0f));
	FpsText = MakeText(FText::GetEmpty(), 16, CIColors::Dim(), false);
	Place(Root, FpsText, FVector2D(0.0f, 0.0f), FVector2D(0.0f, 0.0f), FVector2D(18.0f, 14.0f));

	{
		UBorder* Card = MakeFrame(false, FMargin(36.0f, 18.0f));
		UVerticalBox* CardBox = WidgetTree->ConstructWidget<UVerticalBox>(UVerticalBox::StaticClass());
		Card->SetContent(CardBox);
		ChapterTitle = MakeText(FText::GetEmpty(), 30, CIColors::Cyan());
		ChapterTitle->SetJustification(ETextJustify::Center);
		if (UVerticalBoxSlot* S = CardBox->AddChildToVerticalBox(ChapterTitle)) { S->SetHorizontalAlignment(HAlign_Center); }
		if (UVerticalBoxSlot* S = CardBox->AddChildToVerticalBox(MakeDivider(420.0f))) { S->SetHorizontalAlignment(HAlign_Center); S->SetPadding(FMargin(0.0f, 6.0f)); }
		for (int32 i = 0; i < 3; ++i)
		{
			UTextBlock* Goal = MakeText(FText::GetEmpty(), 16, CIColors::Ice(), false);
			GoalTexts.Add(Goal);
			if (UVerticalBoxSlot* S = CardBox->AddChildToVerticalBox(Goal)) { S->SetHorizontalAlignment(HAlign_Center); S->SetPadding(FMargin(0.0f, 2.0f)); }
		}
		Card->SetVisibility(ESlateVisibility::HitTestInvisible);
		Card->SetRenderOpacity(0.0f);
		Place(Root, Card, FVector2D(0.5f, 0.0f), FVector2D(0.5f, 0.0f), FVector2D(0.0f, 120.0f));
		ChapterCard = Card;
	}

	{
		UBorder* Hint = MakeFrame(false, FMargin(22.0f, 14.0f));
		HintText = MakeText(FText::GetEmpty(), 17, CIColors::Ice(), false);
		HintText->SetAutoWrapText(true);
		USizeBox* HintSize = WidgetTree->ConstructWidget<USizeBox>(USizeBox::StaticClass());
		HintSize->SetWidthOverride(330.0f);
		HintSize->AddChild(HintText);
		Hint->SetContent(HintSize);
		Hint->SetVisibility(ESlateVisibility::HitTestInvisible);
		Hint->SetRenderOpacity(0.0f);
		Place(Root, Hint, FVector2D(0.0f, 0.45f), FVector2D(0.0f, 0.5f), FVector2D(28.0f, 0.0f));
		HintPanel = Hint;
	}

	// Damage direction: four soft red strips at the screen edges.
	for (int32 i = 0; i < 4; ++i)
	{
		UBorder* Edge = WidgetTree->ConstructWidget<UBorder>(UBorder::StaticClass());
		Edge->SetBrushColor(FLinearColor(0.9f, 0.05f, 0.05f, 0.0f));
		Edge->SetVisibility(ESlateVisibility::HitTestInvisible);
		UCanvasPanelSlot* EdgeSlot = Root->AddChildToCanvas(Edge);
		const bool bHorizontal = i == 0 || i == 2;
		EdgeSlot->SetAnchors(i == 0 ? FAnchors(0.25f, 0.0f, 0.75f, 0.0f) : i == 2 ? FAnchors(0.25f, 1.0f, 0.75f, 1.0f)
			: i == 1 ? FAnchors(1.0f, 0.25f, 1.0f, 0.75f) : FAnchors(0.0f, 0.25f, 0.0f, 0.75f));
		EdgeSlot->SetAlignment(i == 0 ? FVector2D(0.5f, 0.0f) : i == 2 ? FVector2D(0.5f, 1.0f) : i == 1 ? FVector2D(1.0f, 0.5f) : FVector2D(0.0f, 0.5f));
		EdgeSlot->SetOffsets(bHorizontal ? FMargin(0.0f, 0.0f, 0.0f, 26.0f) : FMargin(0.0f, 0.0f, 26.0f, 0.0f));
		DamageEdges.Add(Edge);
	}

	HitMarker = MakeText(FText::FromString(TEXT("\u00D7")), 40, FLinearColor::White);
	HitMarker->SetJustification(ETextJustify::Center);
	HitMarker->SetRenderOpacity(0.0f);
	Place(Root, HitMarker, FVector2D(0.5f, 0.5f), FVector2D(0.5f, 0.5f), FVector2D(0.0f, -2.0f));

	auto KeyIcon = [this, Root](const TCHAR* Tex, float X) -> UImage*
	{
		UImage* Icon = WidgetTree->ConstructWidget<UImage>(UImage::StaticClass());
		if (UTexture2D* T = CIAssets::Texture(TEXT("Pickups"), Tex))
		{
			Icon->SetBrushFromTexture(T, false);
		}
		Icon->SetVisibility(ESlateVisibility::Collapsed);
		UCanvasPanelSlot* IconSlot = Place(Root, Icon, FVector2D(0.0f, 1.0f), FVector2D(0.0f, 1.0f), FVector2D(X, -78.0f));
		IconSlot->SetAutoSize(false);
		IconSlot->SetSize(FVector2D(48.0f, 48.0f));
		return Icon;
	};
	RedKeyIcon = KeyIcon(TEXT("T_Pickup_KeyRed"), 300.0f);
	BlueKeyIcon = KeyIcon(TEXT("T_Pickup_KeyBlue"), 356.0f);

	// Ability bar above the health readout: icon, key and cooldown seconds.
	for (int32 i = 0; i < 3; ++i)
	{
		UImage* Icon = WidgetTree->ConstructWidget<UImage>(UImage::StaticClass());
		if (UTexture2D* T = CIAssets::Texture(TEXT("UI"), UCIAbilityComponent::AbilityIcon(i)))
		{
			Icon->SetBrushFromTexture(T, false);
		}
		Icon->SetVisibility(ESlateVisibility::Collapsed);
		UCanvasPanelSlot* IconSlot = Place(Root, Icon, FVector2D(0.0f, 1.0f), FVector2D(0.0f, 1.0f), FVector2D(32.0f + i * 84.0f, -172.0f));
		IconSlot->SetAutoSize(false);
		IconSlot->SetSize(FVector2D(64.0f, 64.0f));
		AbilityIcons.Add(Icon);

		UTextBlock* Label = MakeText(FText::GetEmpty(), 18, CIColors::Ice());
		Label->SetJustification(ETextJustify::Center);
		Label->SetVisibility(ESlateVisibility::Collapsed);
		UCanvasPanelSlot* LabelSlot = Place(Root, Label, FVector2D(0.0f, 1.0f), FVector2D(0.5f, 0.0f), FVector2D(64.0f + i * 84.0f, -108.0f));
		LabelSlot->SetAutoSize(true);
		AbilityTexts.Add(Label);
	}

	PromptText = MakeText(FText::GetEmpty(), 20, CIColors::Cyan());
	PromptText->SetJustification(ETextJustify::Center);
	PromptText->SetVisibility(ESlateVisibility::Collapsed);
	Place(Root, PromptText, FVector2D(0.5f, 0.5f), FVector2D(0.5f, 0.0f), FVector2D(0.0f, 40.0f));

	BossNameText = MakeText(FText::GetEmpty(), 24, CIColors::Ice());
	BossNameText->SetJustification(ETextJustify::Center);
	BossNameText->SetVisibility(ESlateVisibility::Collapsed);
	Place(Root, BossNameText, FVector2D(0.5f, 0.0f), FVector2D(0.5f, 0.0f), FVector2D(0.0f, 100.0f));

	BossBar = WidgetTree->ConstructWidget<UProgressBar>(UProgressBar::StaticClass());
	BossBar->SetFillColorAndOpacity(FLinearColor(0.35f, 0.9f, 1.0f));
	BossBar->SetVisibility(ESlateVisibility::Collapsed);
	UCanvasPanelSlot* BarSlot = Place(Root, BossBar, FVector2D(0.5f, 0.0f), FVector2D(0.5f, 0.0f), FVector2D(0.0f, 136.0f));
	BarSlot->SetAutoSize(false);
	BarSlot->SetSize(FVector2D(640.0f, 18.0f));

	DeathText = MakeText(FText::FromString(TEXT("\u00D6LD\u00DCN")), 72, FLinearColor(0.9f, 0.1f, 0.1f));
	DeathText->SetJustification(ETextJustify::Center);
	DeathText->SetVisibility(ESlateVisibility::Collapsed);
	Place(Root, DeathText, FVector2D(0.5f, 0.4f), FVector2D(0.5f, 0.5f), FVector2D::ZeroVector);

	// Clean footage for the website and store art (-CIDemo -CINoHUD): everything but the weapon in hand is moved off
	// screen. Moved, not hidden, because the tick keeps setting visibility and opacity.
	if (ACIPlayerController::IsDemoMode() && FParse::Param(FCommandLine::Get(), TEXT("CINoHUD")))
	{
		for (UWidget* Child : Root->GetAllChildren())
		{
			if (Child != WeaponImage)
			{
				Child->SetRenderTranslation(FVector2D(-100000.0f, 0.0f));
			}
		}
	}
}

void UCIHUDWidget::ShowMessage(const FText& Message)
{
	if (MessageText)
	{
		MessageText->SetText(CILoc::T(Message));
		MessageTime = GetWorld() ? GetWorld()->GetTimeSeconds() : 0.0f;
	}
}

void UCIHUDWidget::ShowHint(const FText& Hint)
{
	if (HintText)
	{
		HintText->SetText(Hint);
		HintTime = GetWorld() ? GetWorld()->GetTimeSeconds() : 0.0f;
	}
}

void UCIHUDWidget::SetPrompt(const FText& Prompt)
{
	if (PromptText)
	{
		PromptText->SetText(CILoc::T(Prompt));
		PromptText->SetVisibility(Prompt.IsEmpty() ? ESlateVisibility::Collapsed : ESlateVisibility::HitTestInvisible);
	}
}

void UCIHUDWidget::SetKeys(bool bRed, bool bBlue)
{
	if (RedKeyIcon) { RedKeyIcon->SetVisibility(bRed ? ESlateVisibility::HitTestInvisible : ESlateVisibility::Collapsed); }
	if (BlueKeyIcon) { BlueKeyIcon->SetVisibility(bBlue ? ESlateVisibility::HitTestInvisible : ESlateVisibility::Collapsed); }
}

void UCIHUDWidget::ShowHeadshot()
{
	HeadshotTime = GetWorld() ? GetWorld()->GetTimeSeconds() : 0.0f;
}

void UCIHUDWidget::ShowHitMarker(bool bKill)
{
	HitMarkerTime = GetWorld() ? GetWorld()->GetTimeSeconds() : 0.0f;
	bHitMarkerKill = bKill;
}

void UCIHUDWidget::ShowDamageDirection(float RelativeYaw)
{
	const float Now = GetWorld() ? GetWorld()->GetTimeSeconds() : 0.0f;
	const float A = FMath::Abs(RelativeYaw);
	if (A <= 60.0f) { EdgeTimes[0] = Now; }
	if (A >= 120.0f) { EdgeTimes[2] = Now; }
	if (RelativeYaw > 30.0f && RelativeYaw < 150.0f) { EdgeTimes[1] = Now; }
	if (RelativeYaw < -30.0f && RelativeYaw > -150.0f) { EdgeTimes[3] = Now; }
}

void UCIHUDWidget::ShowDeath()
{
	if (DeathText)
	{
		DeathText->SetVisibility(ESlateVisibility::HitTestInvisible);
	}
	if (WeaponImage)
	{
		WeaponImage->SetVisibility(ESlateVisibility::Collapsed);
	}
}

static void SetTextIfChanged(UTextBlock* Block, const FText& Value)
{
	// Setting the same text every frame still invalidates the layout: only touch it when it changes.
	if (Block && !Block->GetText().EqualTo(Value))
	{
		Block->SetText(Value);
	}
}

void UCIHUDWidget::NativeTick(const FGeometry& MyGeometry, float InDeltaTime)
{
	Super::NativeTick(MyGeometry, InDeltaTime);

	if (FpsText)
	{
		// FPS counter (settings): averaged over half a second so it is readable.
		const bool bShow = UCIGameSettings::Get()->bShowFPS;
		FpsText->SetVisibility(bShow ? ESlateVisibility::HitTestInvisible : ESlateVisibility::Collapsed);
		if (bShow)
		{
			++FpsFrames;
			FpsTime += FApp::GetDeltaTime();
			if (FpsTime >= 0.5f)
			{
				SetTextIfChanged(FpsText, FText::FromString(FString::Printf(TEXT("FPS %d"), FMath::RoundToInt(FpsFrames / FpsTime))));
				FpsFrames = 0;
				FpsTime = 0.0f;
			}
		}
	}
	const APlayerController* PC = GetOwningPlayer();
	const APawn* Pawn = PC ? PC->GetPawn() : nullptr;
	const UWorld* World = GetWorld();
	if (!Pawn || !World || !WeaponSlot)
	{
		return;
	}
	const float Now = World->GetTimeSeconds();
	const FCIChapterStats& Chapter = FCIRun::Stats;
	if (SecretText)
	{
		SetTextIfChanged(SecretText, FCIRun::bEndless
			? FText::FromString(CILoc::Printf(TEXT("DALGA %d"), FMath::Max(1, FCIRun::EndlessWave)) + TEXT("   \u00B7   ") + CILoc::Printf(TEXT("EN \u0130Y\u0130 %d"), UCIGameSettings::Get()->BestEndlessWave()))
			: Chapter.SecretsTotal > 0
			? FText::FromString(CILoc::Printf(TEXT("G\u0130ZL\u0130  %d / %d"), Chapter.SecretsFound, Chapter.SecretsTotal))
			: FText::GetEmpty());
	}
	if (ChapterCard && Chapter.SecretsTotal >= 0 && Chapter.StartTime != ShownChapterStart)
	{
		// A chapter has begun: its name and goals.
		ShownChapterStart = Chapter.StartTime;
		ChapterCardTime = Now;
		SetTextIfChanged(ChapterTitle, FText::FromString(FCIRun::bEndless ? CILoc::Tr(TEXT("SONSUZ ARENA")) : CILoc::Tr(FCIRun::ChapterName(Chapter.Chapter))));
		for (int32 i = 0; i < GoalTexts.Num(); ++i)
		{
			if (FCIRun::bEndless)
			{
				static const TCHAR* Lines[] = { TEXT("Dayanabildi\u011Fin kadar dayan."), TEXT("Her 5. dalgada bir boss gelir."), TEXT("Bosslar yetenek b\u0131rak\u0131r.") };
				SetTextIfChanged(GoalTexts[i], CILoc::T(Lines[FMath::Min(i, 2)]));
				continue;
			}
			SetTextIfChanged(GoalTexts[i], FText::FromString(TEXT("\u2022  ") + CIProgress::MissionText(CIProgress::Mission(Chapter.Chapter, i)).ToString()));
		}
	}
	if (ChapterCard)
	{
		const float T = Now - ChapterCardTime;
		ChapterCard->SetRenderOpacity(T < 0.0f || ACIPlayerController::IsDemoMode() ? 0.0f : FMath::Clamp(FMath::Min(T / 0.6f, (7.5f - T) / 1.2f), 0.0f, 1.0f));
	}
	if (HintPanel)
	{
		const float T = Now - HintTime;
		HintPanel->SetRenderOpacity(T < 0.0f ? 0.0f : FMath::Clamp(FMath::Min(T / 0.4f, (7.0f - T) / 0.8f), 0.0f, 1.0f));
		HintPanel->SetRenderTranslation(FVector2D(-40.0f * FMath::Square(FMath::Clamp(1.0f - T / 0.4f, 0.0f, 1.0f)), 0.0f));
	}
	const UCIGameSettings* Options = UCIGameSettings::Get();
	if (Crosshair)
	{
		Crosshair->SetColorAndOpacity(Options->CrosshairColor());
	}
	const UCIWeaponComponent* Weapons = Pawn->FindComponentByClass<UCIWeaponComponent>();
	const UCIHealthComponent* Health = Pawn->FindComponentByClass<UCIHealthComponent>();

	if (Health)
	{
		SetTextIfChanged(HealthText, FText::FromString(CILoc::Printf(TEXT("CAN %d"), FMath::CeilToInt(Health->Health))));
		SetTextIfChanged(ArmorText, FText::FromString(CILoc::Printf(TEXT("ZIRH %d"), FMath::CeilToInt(Health->Armor))));
		const float Flash = FMath::Clamp(0.45f - (Now - Health->GetLastDamageTime()) * 1.2f, 0.0f, 0.45f) * Options->FlashScale;
		DamageFlash->SetBrushColor(FLinearColor(0.8f, 0.0f, 0.0f, Flash));
	}

	if (Weapons)
	{
		if (const FCIWeaponDef* Def = Weapons->GetCurrentDef())
		{
			SetTextIfChanged(WeaponNameText, CILoc::T(Def->DisplayName));
			SetTextIfChanged(AmmoText, Def->AmmoType == ECIAmmoType::None
				? FText::FromString(TEXT("--"))
				: FText::AsNumber(Weapons->GetAmmo(Def->AmmoType)));
		}
		for (int32 i = 0; i < SlotTexts.Num(); ++i)
		{
			const FLinearColor Color = i == Weapons->GetCurrentIndex() ? CIColors::Cyan()
				: (Weapons->IsOwned(i) ? CIColors::Ice() : CIColors::Dim());
			SlotTexts[i]->SetColorAndOpacity(FSlateColor(Color));
		}

		UTexture2D* Tex = Weapons->GetCurrentFrame();
		if (Tex != ShownWeaponTex)
		{
			ShownWeaponTex = Tex;
			if (Tex)
			{
				WeaponImage->SetBrushFromTexture(Tex, false);
			}
			WeaponImage->SetVisibility(Tex ? ESlateVisibility::HitTestInvisible : ESlateVisibility::Collapsed);
		}

		if (Tex)
		{
			// Integer pixel scale so the art stays crisp; the weapon fills about 45% of the screen height.
			const float ViewHeight = MyGeometry.GetLocalSize().Y;
			const FVector2D TS = CIAssets::TexSize(Tex);
			const float Scale = FMath::Max(1.0f, FMath::FloorToFloat(ViewHeight * 0.45f / TS.Y));
			const FVector2D Size(TS.X * Scale, TS.Y * Scale);
			const float Unit = Size.Y / 160.0f;   // the bob does not depend on the resolution of the art

			const float Speed = FMath::Min(Pawn->GetVelocity().Size2D() / 450.0f, 1.0f);
			BobTime += InDeltaTime * (2.0f + 7.0f * Speed);
			const float BobX = FMath::Sin(BobTime) * 5.0f * Unit * Speed * Options->BobScale;
			const float BobY = FMath::Abs(FMath::Cos(BobTime)) * 3.0f * Unit * Speed * Options->BobScale;
			const float Lower = Weapons->GetLowerAmount() * Size.Y * 0.9f;

			WeaponSlot->SetSize(Size);
			WeaponSlot->SetPosition(FVector2D(BobX, BobY + Lower));
		}
	}

	if (BossBar && BossNameText)
	{
		const ACIBoss* Boss = ACIBoss::GetActive();
		const ESlateVisibility Vis = Boss ? ESlateVisibility::HitTestInvisible : ESlateVisibility::Collapsed;
		BossBar->SetVisibility(Vis);
		BossNameText->SetVisibility(Vis);
		if (Boss)
		{
			const bool bShield = Boss->IsShielded();
			SetTextIfChanged(BossNameText, bShield ? FText::FromString(CILoc::Tr(Boss->BossName.ToString()) + CILoc::Tr(TEXT("   [KALKAN: Q \u00B7 F \u00B7 R]"))) : CILoc::T(Boss->BossName));
			BossBar->SetPercent(Boss->GetHealthFraction());
			const float Pulse = 0.5f + 0.5f * FMath::Sin(Now * 6.0f);
			BossBar->SetFillColorAndOpacity(bShield ? FLinearColor(0.75f + 0.25f * Pulse, 0.95f, 1.0f)
				: Boss->IsEnraged() ? FLinearColor(0.7f, 0.35f, 1.0f) : FLinearColor(0.35f, 0.9f, 1.0f));
		}
	}

	if (const UCIAbilityComponent* Abilities = Pawn->FindComponentByClass<UCIAbilityComponent>())
	{
		for (int32 i = 0; i < AbilityIcons.Num(); ++i)
		{
			const bool bHas = FCIRun::HasAbility(i);
			const ESlateVisibility Vis = bHas ? ESlateVisibility::HitTestInvisible : ESlateVisibility::Collapsed;
			AbilityIcons[i]->SetVisibility(Vis);
			AbilityTexts[i]->SetVisibility(Vis);
			if (!bHas)
			{
				continue;
			}
			const float Remaining = Abilities->GetRemaining(i);
			const bool bReady = Remaining <= 0.0f;
			AbilityIcons[i]->SetRenderOpacity(bReady ? 1.0f : 0.3f);
			AbilityIcons[i]->SetColorAndOpacity(bReady ? FLinearColor(1.0f, 1.0f, 1.0f, 0.85f + 0.15f * FMath::Sin(Now * 4.0f + i)) : FLinearColor(0.5f, 0.6f, 0.7f, 1.0f));
			SetTextIfChanged(AbilityTexts[i], FText::FromString(bReady ? UCIAbilityComponent::AbilityKey(i)
				: FString::Printf(TEXT("%s %d"), *UCIAbilityComponent::AbilityKey(i), FMath::CeilToInt(Remaining))));
			AbilityTexts[i]->SetColorAndOpacity(FSlateColor(bReady ? CIColors::Cyan() : CIColors::Dim()));
		}
	}

	for (int32 i = 0; i < DamageEdges.Num(); ++i)
	{
		const float Alpha = FMath::Clamp(0.75f - (Now - EdgeTimes[i]) * 1.2f, 0.0f, 0.75f);
		DamageEdges[i]->SetBrushColor(FLinearColor(0.9f, 0.05f, 0.05f, Alpha));
	}
	if (HitMarker)
	{
		const float Age = Now - HitMarkerTime;
		const float Life = bHitMarkerKill ? 0.35f : 0.15f;
		HitMarker->SetRenderOpacity(Age < Life ? 1.0f - Age / Life : 0.0f);
		const bool bHead = Now - HeadshotTime < 0.25f;
		HitMarker->SetColorAndOpacity(FSlateColor(bHitMarkerKill ? FLinearColor(1.0f, 0.25f, 0.2f) : bHead ? FLinearColor(1.0f, 0.82f, 0.3f) : FLinearColor::White));
		HitMarker->SetRenderScale(FVector2D(bHitMarkerKill ? 1.5f : bHead ? 1.3f : 1.0f));
	}

	const float MessageAge = Now - MessageTime;
	MessageText->SetRenderOpacity(MessageAge < 2.0f ? 1.0f : FMath::Clamp(1.0f - (MessageAge - 2.0f), 0.0f, 1.0f));
}
