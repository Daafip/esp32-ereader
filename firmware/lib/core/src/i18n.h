// UI texts in English and Dutch (Settings -> Language). One table: every line
// holds an id with its English and Dutch text, so the two can't drift apart.
// UTF-8, written as escapes; the UI fonts cover codepage 1252.
#pragma once

#include <stdint.h>

enum class Lang : uint8_t { En, Nl, Count };

#define T5_STRINGS(X)                                                                      \
  /* main menu */                                                                          \
  X(Resume, "Resume", "Verder lezen")                                                      \
  X(Chapters, "Chapters", "Hoofdstukken")                                                  \
  X(Bookmarks, "Bookmarks", "Bladwijzers")                                                 \
  X(GoTo, "Go to position", "Ga naar positie")                                             \
  X(Library, "Library", "Bibliotheek")                                                     \
  X(Statistics, "Statistics", "Statistieken")                                              \
  X(WifiTransfer, "Wi-Fi transfer", "Wifi-overdracht")                                     \
  X(Settings, "Settings", "Instellingen")                                                  \
  X(About, "About", "Over")                                                                \
  X(Lock, "Lock", "Vergrendelen")                                                          \
  X(Sleep, "Sleep", "Slapen")                                                              \
  /* footer actions */                                                                     \
  X(Open, "open", "open")                                                                  \
  X(Back, "back", "terug")                                                                 \
  X(MenuAction, "menu", "menu")                                                            \
  X(Menu, "Menu", "Menu")                                                                  \
  X(Go, "go", "ga")                                                                        \
  X(Edit, "edit", "wijzig")                                                                \
  X(ShowPage, "show page", "toon pagina")                                                  \
  X(ShowWifi, "show Wi-Fi", "toon wifi")                                                   \
  X(Done, "done", "klaar")                                                                 \
  X(Retry, "retry", "opnieuw")                                                             \
  /* messages */                                                                           \
  X(CannotOpenBook, "Cannot open book", "Kan boek niet openen")                            \
  X(ReadError, "Read error", "Leesfout")                                                   \
  X(CardRemoved, "Was the card removed?", "Is de kaart eruit gehaald?")                    \
  X(NoBooksYet, "No books yet", "Nog geen boeken")                                         \
  X(NoBooksLine1, "Upload them over Wi-Fi, or copy", "Stuur ze via wifi, of kopieer")      \
  X(NoBooksLine2, ".t5b files to /books on the card", ".t5b-bestanden naar /books")        \
  X(NoCard, "No SD card", "Geen SD-kaart")                                                 \
  X(NoCardLine1, "Insert a FAT32 card", "Plaats een FAT32-kaart")                          \
  X(NoCardLine2, "with books in /books", "met boeken in /books")                           \
  X(BatteryLow, "Battery low", "Batterij bijna leeg")                                      \
  X(BatteryLine1, "Charge the reader,", "Laad de lezer op")                                \
  X(BatteryLine2, "then press a button", "en druk dan op een knop")                        \
  X(RetryAnyButton, "Press any button to try again", "Druk op een knop om het opnieuw te proberen") \
  X(RetryButton, "Press the button to try again", "Druk op de knop om het opnieuw te proberen") \
  X(RetryTap, "Tap the screen to try again", "Tik op het scherm om het opnieuw te proberen") \
  X(SleepAnyButton, "Sleeping  \xC2\xB7  press any button", "Slaapt  \xC2\xB7  druk op een knop") \
  X(SleepButton, "Sleeping  \xC2\xB7  press the button", "Slaapt  \xC2\xB7  druk op de knop") \
  X(OffPowerButton, "Off  \xC2\xB7  press the power button to read on",                     \
    "Uit  \xC2\xB7  aan/uit-knop om verder te lezen")                                      \
  X(OffSwitch, "Off  \xC2\xB7  press the switch to read on",                                \
    "Uit  \xC2\xB7  druk de schakelaar in om verder te lezen")                             \
  X(NothingHere, "Nothing here", "Niets te zien")                                          \
  X(PageOf, "Page %u of %u", "Pagina %u van %u")                                           \
  X(PageN, "Page %u", "Pagina %u")                                                         \
  X(New, "new", "nieuw")                                                                   \
  X(BooksN, "%u books", "%u boeken")                                                       \
  /* about */                                                                              \
  X(Firmware, "Firmware", "Firmware")                                                      \
  X(Battery, "Battery", "Batterij")                                                        \
  X(Book, "Book", "Boek")                                                                  \
  X(Position, "Position", "Positie")                                                       \
  X(Memory, "Memory", "Geheugen")                                                          \
  X(WakeToPage, "Wake to page", "Wekken tot pagina")                                       \
  X(UsbPower, "USB power", "USB-voeding")                                                  \
  X(Charging, "charging", "laadt op")                                                      \
  X(PositionValue, "page %u/%u  \xC2\xB7  ch. %d/%d", "pagina %u/%u  \xC2\xB7  hfst. %d/%d") \
  X(MemoryValue, "card %s free  \xC2\xB7  %u KB RAM", "kaart %s vrij  \xC2\xB7  %u KB RAM")  \
  X(WakeValue, "%u ms  \xC2\xB7  %u wakes", "%u ms  \xC2\xB7  %u keer gewekt")             \
  /* Wi-Fi transfer */                                                                     \
  X(JoinWifi, "Join the Wi-Fi", "Verbind met de wifi")                                     \
  X(Network, "Network", "Netwerk")                                                         \
  X(Password, "Password", "Wachtwoord")                                                    \
  X(OpenThePage, "Open the page", "Open de pagina")                                        \
  X(Address, "Address", "Adres")                                                           \
  X(Code, "Code", "Code")                                                                  \
  X(StepOf, "Step %d of 2", "Stap %d van 2")                                               \
  X(Received, "Received %s", "Ontvangen: %s")                                              \
  X(Deleted, "Deleted %s", "Verwijderd: %s")                                               \
  X(Moved, "Moved %s", "Verplaatst: %s")                                                   \
  X(UpdatingFirmware, "Updating firmware...", "Firmware bijwerken...")                     \
  X(FirmwareUpdated, "Firmware updated, restarting", "Firmware bijgewerkt, herstart")      \
  X(SettingsChanged, "Settings changed", "Instellingen gewijzigd")                         \
  /* bookmarks */                                                                          \
  X(BookmarkHere, "Bookmark this page", "Bladwijzer op deze pagina")                       \
  X(RemoveBookmarkHere, "Remove bookmark here", "Bladwijzer hier weghalen")                \
  /* lock */                                                                               \
  X(Locked, "Locked", "Vergrendeld")                                                       \
  X(UnlockMenu, "hold MENU", "houd MENU vast")                \
  X(UnlockHold, "long hold", "lang vasthouden")               \
  X(UnlockTouch, "long press", "lang drukken")                \
  /* statistics */                                                                         \
  X(Today, "Today", "Vandaag")                                                             \
  X(Streak, "Streak", "Reeks")                                                             \
  X(DaysRead, "Days read", "Dagen gelezen")                                                \
  X(Total, "Total", "Totaal")                                                              \
  X(ThisBook, "This book", "Dit boek")                                                     \
  X(PagesMinutes, "%u pages  \xC2\xB7  %u min", "%u pagina's  \xC2\xB7  %u min")           \
  X(PagesHours, "%u pages  \xC2\xB7  %u h %u min", "%u pagina's  \xC2\xB7  %u u %u min")    \
  X(StreakValue, "%u days  \xC2\xB7  best %u", "%u dagen  \xC2\xB7  beste %u")             \
  X(ClockNotSet, "clock not set: start Wi-Fi once", "klok niet gezet: start de wifi")      \
  /* settings */                                                                           \
  X(SetSleepScreen, "Sleep screen", "Slaapscherm")                                         \
  X(SetStatusBar, "Status bar", "Statusbalk")                                              \
  X(SetFlip, "Flip screen", "Scherm omdraaien")                                            \
  X(SetOrientation, "Orientation", "Schermstand")                                          \
  X(SetHoldMenu, "Hold MENU", "MENU vasthouden")                                           \
  X(SetLongHold, "Long hold", "Lang vasthouden")                                           \
  X(SetLongPress, "Long press", "Lang drukken")                                            \
  X(SetLockOnSleep, "Lock when asleep", "Vergrendel bij slapen")                           \
  X(SetLanguage, "Language", "Taal")                                                       \
  X(SetFullRefresh, "Full refresh", "Volledig verversen")                                  \
  X(SetHoldTime, "Hold time", "Vasthoudtijd")                                              \
  X(SetIdleSleep, "Idle sleep", "Slapen na")                                               \
  X(SetSleepAfterPage, "Sleep after page", "Slapen na elke pagina")                        \
  X(SetWakeRefresh, "Wake refresh", "Verversen na wekken")                                 \
  X(EveryN, "every %u", "elke %u")                                                         \
  X(ChaptersOnly, "chapters only", "alleen hoofdstukken")                                  \
  X(On, "on", "aan")                                                                       \
  X(Off, "off", "uit")                                                                     \
  X(WakeRewrite, "rewrite", "herschrijven")                                                \
  X(WakeRetain, "retain", "bewaren")                                                       \
  X(WakeFull, "full", "volledig")                                                          \
  X(ScreenBook, "book", "boek")                                                            \
  X(ScreenCover, "cover", "omslag")                                                        \
  X(ScreenPictures, "pictures", "afbeeldingen")                                            \
  X(ScreenPage, "keep page", "pagina laten staan")                                         \
  X(ScreenPictureBook, "picture + book", "afbeelding + boek")                              \
  X(BarFull, "full", "volledig")                                                           \
  X(BarMinimal, "minimal", "minimaal")                                                     \
  X(BarHidden, "hidden", "verborgen")                                                      \
  X(HoldSleep, "sleep", "slapen")                                                          \
  X(HoldBookmark, "bookmark", "bladwijzer")                                                \
  X(HoldLock, "lock", "vergrendelen")                                                      \
  X(HoldOpenMenu, "menu", "menu")                                                          \
  X(OrientPortrait, "portrait", "staand")                                                  \
  X(OrientPortraitFlip, "portrait 180\xC2\xB0", "staand 180\xC2\xB0")                       \
  X(OrientLandscape, "landscape", "liggend")                                               \
  X(OrientLandscapeFlip, "landscape 180\xC2\xB0", "liggend 180\xC2\xB0")                    \
  /* a book made for the other orientation (boards that turn) */                           \
  X(MadeForPortrait, "Made for portrait", "Opgemaakt voor staand")                        \
  X(MadeForLandscape, "Made for landscape", "Opgemaakt voor liggend")                     \
  X(OtherScreenLine1, "Turn the screen in Settings,", "Draai het scherm in Instellingen")  \
  X(OtherScreenLine2, "or restyle it on the Wi-Fi page", "of pas de opmaak aan via wifi") \
  X(BackAnyButton, "Press any button to go back", "Druk op een knop om terug te gaan")     \
  /* FireBeetle 7.5" without a card: books in the flash */                                 \
  X(NoBooksFlash1, "Upload them over Wi-Fi", "Stuur ze via wifi")                          \
  X(NoBooksFlash2, "(no card: room for ~%u pages)", "(geen kaart: plek voor ~%u pagina's)")  \
  X(MemoryFlashValue, "flash %s free  \xC2\xB7  %u KB RAM", "flash %s vrij  \xC2\xB7  %u KB RAM") \
  X(FileDamaged, "The file may be damaged", "Het bestand is misschien beschadigd")         \
  X(NoFlash, "No book storage", "Geen boekenopslag")                                       \
  X(NoFlashLine1, "Flash this firmware again", "Flash deze firmware opnieuw")              \
  X(NoFlashLine2, "over USB", "via USB")                                                  \
  /* book server (Home Assistant add-on; src/bookserver.h) */                              \
  X(BookServer, "Book server", "Boekenserver")                                             \
  X(Newest, "Newest", "Nieuwste")                                                          \
  X(Authors, "Authors", "Auteurs")                                                         \
  X(Titles, "Titles A\xE2\x80\x93Z", "Titels A\xE2\x80\x93Z")                              \
  X(ChooseProfile, "Choose a profile", "Kies een profiel")                                 \
  X(Connecting, "Connecting...", "Verbinden...")                                           \
  X(NoServerSet, "No book server set", "Geen boekenserver ingesteld")                      \
  X(SetOnPage1, "Enter it on the reader's page:", "Vul het in op de pagina van de lezer:")  \
  X(SetOnPage2, "Wi-Fi transfer, then Settings", "Wifi-overdracht, dan Instellingen")      \
  X(BadAddress, "Bad book server address", "Ongeldig adres van de boekenserver")           \
  X(NoHomeWifi, "No home Wi-Fi set", "Geen wifi thuis ingesteld")                          \
  X(WifiNotJoined, "No Wi-Fi connection", "Geen wifiverbinding")                           \
  X(OutOfReach, "Is the network in reach?", "Is het netwerk binnen bereik?")               \
  X(ServerUnreachable, "Book server unreachable", "Boekenserver onbereikbaar")             \
  X(NoAnswer, "no answer", "geen antwoord")                                                \
  X(Typesetting, "Typesetting", "Opmaken")                                                 \
  X(AheadInLine, "%u ahead in the queue", "%u voor in de wachtrij")                        \
  X(Downloading, "Downloading", "Downloaden")                                              \
  X(BytesOf, "%s of %s", "%s van %s")                                                      \
  X(Downloaded, "Downloaded", "Gedownload")                                                \
  X(ReadAction, "read", "lees")                                                            \
  X(MoreAction, "more", "meer")                                                            \
  X(ChooseAPart, "Too big: choose a part", "Te groot: kies een deel")                      \
  X(PagesRange, "Pages %u\xE2\x80\x93%u", "Pagina's %u\xE2\x80\x93%u")                     \
  X(NotEnoughRoom, "Not enough space", "Niet genoeg ruimte")                               \
  X(RoomFree, "%s free on the reader", "%s vrij op de lezer")                              \
  X(CannotTypeset, "Could not typeset it", "Opmaken mislukt")                              \
  X(DownloadFailed, "Download failed", "Downloaden mislukt")                               \
  X(ConnectionLost, "connection lost", "verbinding verbroken")                             \
  X(CannotWrite, "cannot write the file", "kan het bestand niet schrijven")                \
  X(TookTooLong, "took too long", "duurde te lang")                                        \
  /* reading position sync over MQTT (src/syncer.h) */                                      \
  X(SetSync, "Sync position", "Positie delen")                                             \
  X(SyncWithWifi, "with Wi-Fi", "met wifi")                                                \
  X(SyncAutomatic, "automatic", "automatisch")                                             \
  X(SyncNow, "Sync now", "Positie nu delen")                                               \
  X(Synced, "Position synced", "Positie gedeeld")                                          \
  X(SyncedCounts, "%u sent  \xC2\xB7  %u received", "%u verstuurd  \xC2\xB7  %u ontvangen") \
  X(SyncElsewhere, "Read on elsewhere", "Elders verder gelezen")                           \
  X(SyncWhere, "%u%% on %s", "%u%% op %s")                                                 \
  X(SyncGoToPage, "Go to page %u?", "Naar pagina %u?")                                    \
  X(SyncOtherPart, "in another part: page %u", "in een ander deel: pagina %u")            \
  X(SyncStay, "stay", "blijf")                                                             \
  X(AnotherReader, "another reader", "een andere lezer")                                   \
  X(NoBrokerSet, "No MQTT broker set", "Geen MQTT-broker ingesteld")                       \
  X(BadBroker, "Bad MQTT broker address", "Ongeldig adres van de MQTT-broker")             \
  X(BrokerUnreachable, "MQTT broker unreachable", "MQTT-broker onbereikbaar")             \
  X(LoginRefused, "MQTT login refused", "MQTT-login geweigerd")                            \
  X(CheckUserOnPage, "Check user and password on the page", "Controleer gebruiker en wachtwoord")

enum class S : uint16_t {
#define T5_STRING_ID(id, en, nl) id,
  T5_STRINGS(T5_STRING_ID)
#undef T5_STRING_ID
      Count
};

void setLanguage(Lang lang);
Lang language();
const char *tr(S id);
const char *tr(S id, Lang lang);
const char *languageName(Lang lang);  // in that language: "English", "Nederlands"
