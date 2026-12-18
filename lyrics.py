#include <Wire.h>
#include <LiquidCrystal_I2C.h>

// Change these to (16, 2) if using a 16x2 LCD
#define LCD_COLS 20
#define LCD_ROWS 4

LiquidCrystal_I2C lcd(0x27, LCD_COLS, LCD_ROWS);

byte musicNote[8] = {
  0b00100, 0b00110, 0b00101, 0b00101,
  0b00100, 0b11100, 0b11100, 0b00000
};

void setup() {
  Serial.begin(115200);
  Serial.setTimeout(10);
  lcd.init();
  lcd.begin(LCD_COLS, LCD_ROWS);
  lcd.createChar(0, musicNote);
  lcd.backlight();
  lcd.setCursor(0, 0);
  lcd.print("Lyric Display Ready!");
}

void loop() {
  if (Serial.available() > 0) {
    String text = Serial.readStringUntil('\n');
    text.replace("\r", "");
    lcd.clear();

    if (text == "~MUSIC~") {
      int col = (LCD_COLS - 12) / 2;
      int row = (LCD_ROWS > 2) ? 1 : 0;
      lcd.setCursor(col, row);
      lcd.write(byte(0));
      lcd.print(" Music... ");
      lcd.write(byte(0));
      return;
    }

    int row = 0, start = 0;
    while (row < LCD_ROWS) {
      int pipeIndex = text.indexOf('|', start);
      String line = (pipeIndex == -1) ? text.substring(start) : text.substring(start, pipeIndex);
      lcd.setCursor(0, row);
      lcd.print(line);
      if (pipeIndex == -1) break;
      start = pipeIndex + 1;
      row++;
    }
  }
}
