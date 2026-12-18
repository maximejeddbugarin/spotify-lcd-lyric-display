#include <Wire.h>
#include <LiquidCrystal_I2C.h>

LiquidCrystal_I2C lcd(0x27, 20, 4); // Use 0x3F if needed

// Custom 5x8 pixel eighth-note icon (♪)
byte musicNote[8] = {
  0b00100,
  0b00110,
  0b00101,
  0b00101,
  0b00100,
  0b11100,
  0b11100,
  0b00000
};

void setup() {
  Serial.begin(115200);
  Serial.setTimeout(10);
  lcd.init();
  lcd.begin(20, 4);
  lcd.createChar(0, musicNote); // Save note icon as character 0
  lcd.backlight();
  lcd.setCursor(0, 0);
  lcd.print("20x4 Fast Ready!");
}

void loop() {
  if (Serial.available() > 0) {
    String text = Serial.readStringUntil('\n');
    text.replace("\r", "");
    lcd.clear();

    // Show musical note icon during instrumental breaks
    if (text == "~MUSIC~") {
      lcd.setCursor(4, 1);
      lcd.write(byte(0));
      lcd.print(" Music... ");
      lcd.write(byte(0));
      return;
    }

    int row = 0;
    int start = 0;

    while (row < 4) {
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
