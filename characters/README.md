# Дело №001 • Пробы братьев Воронцовых

Файлы Mark_A, Leva_A, Mark_B и Leva_B содержат по одному персонажу в исходной позе. При импорте в Blender используйте glTF 2.0. Каждая модель включает 163 кости, из них 30 костей пальцев. На скелет не наложены анимационные клипы. Контакт с реквизитом и лицевую анимацию нужно проверять в каждом кадре.

## Источники

- [MakeHuman Community](https://github.com/makehumancommunity/makehuman/tree/a8bc2d54ff0ac92e78ff71431b1023eda42bf482/makehuman/data) — основа hm08, параметры формы, скелет, веса и глаза. Лицензия CC0 указана в материалах репозитория.
- [MakeHuman Assets](https://github.com/dmaugis/makehuman-py3-assets/tree/2f4033a364a7e97479e17ed630ccb999395730c6/base) — волосы short01/02, брови 009/011/012, ресницы 01, текстуры, одежда male_casualsuit05 и 01, обувь shoes03 и 06. В репозитории указана AGPL-3.0. Правообладатели исходных материалов включают Data Collection AB, Joel Palmius и Jonas Hauquier. Уведомления и лицензии сохранены в исходниках.
- Внешность, форма головы, пропорции, настройка материалов, щетина, дополнительные пряди, кепка, наушники, привязка к скелету и сборка переносимых GLB подготовлены для этого проекта. Скрипты сборки поставляются на условиях AGPL-3.0.

## Сборка

Рабочая среда использует Blender 4.3, Python 3.12, NumPy, Pillow и ImageMagick. Для проверки нужен Node.js с gltf-validator. Дополнительная визуализация использует OpenEXR и oidn 0.2.1. В новой директории со скриптами запустите следующие команды.

```bash
mkdir -p ../scratch build casting
git clone https://github.com/makehumancommunity/makehuman.git ../scratch/mh
git -C ../scratch/mh checkout a8bc2d54ff0ac92e78ff71431b1023eda42bf482
GIT_LFS_SKIP_SMUDGE=1 git clone https://github.com/dmaugis/makehuman-py3-assets.git ../scratch/assets
GIT_LFS_SKIP_SMUDGE=1 git -C ../scratch/assets checkout 2f4033a364a7e97479e17ed630ccb999395730c6
(cd ../scratch && python "$OLDPWD/fetch.py" assets/base/{hair/short0{1,2}/*[12]_diffuse.png,clothes/male_casualsuit0{1,5}/*_{diffuse,normal}.png,clothes/shoes0{3,6}/*diffuse.png,eyebrows/eyebrow0{09,12,11}/*.png,eyelashes/eyelashes01/*.png,eyes/materials/{grey,green,deepblue,brownlight}_eye.png,skins/textures/young_lightskinned_male_diffuse{2,3}.png})
bash export.sh A1 A2 B1 B2
python pack.py A1 A2 B1 B2
npm install --prefix build gltf-validator
bash review.sh A B
```

Скрипт review.sh проверяет каждую модель, импортирует её в Blender, сгибает пальцы на обеих руках, возвращает их в исходную позу и выводит контрольный кадр каждой пары.

## Артём и мать

[Артём](Artem.glb) · [Мать](Mother.glb)

Модели в исходной позе для повторной анимации. Скелет MakeHuman, повороты пальцев, семь морфов лица. Материалы GLB упрощены для переноса между редакторами. У матери материал костюма одноцветный. Клип интервью и освещение комнаты в файлы персонажей не входят.

Исходники адаптации находятся в family-source, лицензия AGPL-3.0. Использованы те же репозитории и ревизии, что для братьев. Для повторного экспорта разверните папки mh и assets аналогично инструкции выше рядом с family-source в scratch. Скопируйте из assets/base исходные PNG для young_lightskinned_female_diffuse, male_casualsuit02_diffuse, female_casualsuit01_diffuse, short02_diffuse, ponytail01_diffuse, eyebrow011 и brownlight_eye в scratch/tex. Нужны полноценные PNG из Git LFS. Требуются Python, NumPy, SciPy, Pillow, ModernGL и EGL.

```bash
cd family-source
mkdir -p build/n casting
export PYTHONPATH="$PWD:$PWD/scene01:$PWD/scene02:$PWD/next"
cd next
python assets.py
```
