# Farm Dance Party — AI video

**Файлы**
- `farm_dance_party.mp4` — основной ролик, 1920×1080, 30 fps, 1 мин 12 с, звук AAC 192 kbps (48 МБ)
- `farm_dance_party_web.mp4` — облегчённая версия для загрузки на YouTube / соцсети (22 МБ)
- `thumbnail.jpg` — обложка 1280×720

**Что внутри**
- Английская озвучка (детский мультяшный голос) + синтезированная танцевальная музыка 120 BPM (роялти-фри, сгенерирована скриптом `tools/make_music.py`)
- 6 танцующих животных: корова, свинья, курица, овца, утка, лошадь — «прыгают» в ритм музыки
- Ферма: солнечный день → закат в финале
- Субтитры-плашки для каждой сцены, ноты и конфетти, 9 сцен

**Сценарий (английский)**
1. Welcome to the Farm!
2. The Cow says MOO!
3. The Pig says OINK!
4. The Chicken says CLUCK!
5. The Sheep says BAA!
6. The Duck says QUACK!
7. The Horse says NEIGH!
8. Everybody Dance!
9. Great job, little dancers!

**Как пересобрать** (нужны `numpy pillow opencv-python-headless imageio-ffmpeg`):
```
python tools/cutout.py       # вырезать персонажей из белого фона
python tools/make_music.py   # сгенерировать музыку
python tools/make_video.py   # собрать видео
```

---

# Fruit Counting Party — AI video #2

**Файлы**
- `fruit_counting_party.mp4` — 1920×1080, 30 fps, 1 мин 15 с (41 МБ)
- `fruit_counting_party_web.mp4` — облегчённая версия (19 МБ)
- `fruit_thumbnail.jpg` — обложка 1280×720

**Отличие сценария от первого ролика**
- Не «кто как говорит», а **счёт и цвета**: каждый фрукт = число от 1 до 6 и цвет
- Кадр с карточкой-цифрой + плашкой названия и подписью «3 juicy oranges»
- Финал: фрукты «летят» в блендер → появляется смузи (сцена `mixing`)
- Закатный пикник на пледе с шестью персонажами и рядом цифр 1–6

**Сценарий (английский)**
1. Welcome to the fruit garden! … counting fruit
2. Number one! One shiny red apple
3. Number two! Two yellow bananas
4. Number three! Three round orange oranges
5. Number four! Four sweet little strawberries
6. Number five! Five purple grapes
7. Number six! Six big watermelon slices
8. Now let's make a smoothie! Blend, blend, blend!
9. Six fruit friends, twenty one yummy fruits… See you at the fruit picnic!

**Музыка**: отдельная тема — 108 BPM, фа мажор, маримба + глюкеншпиль + укулеле (`tools/make_music_fruit.py`)

**Сборка**: `python tools/cutout_fruit.py && python tools/make_music_fruit.py && python tools/make_video_fruit.py`
