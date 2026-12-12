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
