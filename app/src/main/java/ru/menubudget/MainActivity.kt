package ru.menubudget

import android.os.Bundle
import android.os.VibrationEffect
import android.os.Vibrator
import android.content.Context
import androidx.activity.ComponentActivity
import androidx.activity.compose.BackHandler
import androidx.activity.compose.setContent
import androidx.compose.animation.*
import androidx.compose.animation.core.*
import androidx.compose.foundation.*
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.lazy.*
import androidx.compose.foundation.shape.*
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.*
import androidx.compose.ui.draw.*
import androidx.compose.ui.graphics.*
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.input.KeyboardType
import androidx.compose.ui.unit.*
import kotlinx.coroutines.delay
import org.json.JSONArray
import org.json.JSONObject

private val Forest = Color(0xFF073D32)
private val ForestLight = Color(0xFF125849)
private val Orange = Color(0xFFFF8A35)
private val Yellow = Color(0xFFFFD451)
private val Ink = Color(0xFF18372F)
private val Muted = Color(0xFF71817B)
private val shops = listOf("Пятёрочка" to "₽", "Магнит" to "₽", "Перекрёсток" to "₽₽", "Лента" to "₽₽", "Дикси" to "₽", "Ашан" to "₽₽", "ВкусВилл" to "₽₽₽", "Светофор" to "₽", "Чижик" to "₽")
private val scenarios = listOf("Рацион на неделю" to "🥗", "Новогодний стол" to "🎄", "Праздничный ужин" to "🍽️", "Меню на 3 дня" to "🗓️")
private val appliances = listOf("Духовка", "Плита", "Мультиварка", "Микроволновка", "Блендер", "Аэрогриль")
private val exclusions = listOf("Без орехов", "Без молочного", "Без глютена", "Без морепродуктов", "Без мяса", "Без яиц")

class MainActivity : ComponentActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        requestedOrientation = android.content.pm.ActivityInfo.SCREEN_ORIENTATION_PORTRAIT
        window.statusBarColor = android.graphics.Color.rgb(7,61,50)
        window.navigationBarColor = android.graphics.Color.rgb(7,61,50)
        window.decorView.systemUiVisibility = 0
        setContent { MenuApp() }
    }
}

data class Ingredient(val name: String, val amount: String, val cost: Int)
data class Dish(val category: String, val title: String, val description: String, val ingredients: List<Ingredient>, val recipe: List<String>, val tags: Set<String> = emptySet())
data class Product(val name: String, val amount: String, val price: Int)

private val recipeBook = listOf(
    Dish("Завтраки", "Овсяная каша с яблоком", "Тёплый завтрак с корицей", listOf(Ingredient("Овсяные хлопья", "300 г", 65), Ingredient("Яблоки", "2 шт", 90), Ingredient("Корица", "1 уп.", 30)), listOf("Залейте хлопья водой или молоком и варите 5–7 минут.", "Добавьте нарезанное яблоко и корицу."), setOf("Без орехов","Без глютена")),
    Dish("Завтраки", "Пшённая каша с тыквой", "Сытная каша на плите", listOf(Ingredient("Пшено", "250 г", 55), Ingredient("Тыква", "300 г", 65)), listOf("Промойте пшено горячей водой.", "Варите с кусочками тыквы 20 минут до мягкости."), setOf("Плита","Без мяса","Без молочного","Без орехов","Без глютена")),
    Dish("Завтраки", "Яичные гренки", "Быстрый горячий завтрак", listOf(Ingredient("Хлеб", "1 буханка", 55), Ingredient("Яйца", "4 шт", 55)), listOf("Взбейте яйца с щепоткой соли.", "Обмакните хлеб и обжарьте с двух сторон."), setOf("Плита","Без орехов")),
    Dish("Завтраки", "Творожные оладьи", "Нежные оладьи к чаю", listOf(Ingredient("Творог", "300 г", 110), Ingredient("Яйца", "2 шт", 28), Ingredient("Мука", "100 г", 18)), listOf("Смешайте творог, яйца и муку.", "Жарьте небольшие оладьи на среднем огне."), setOf("Плита","Без орехов")),
    Dish("Завтраки", "Рисовая каша с бананом", "Мягкий сладкий завтрак", listOf(Ingredient("Рис", "200 г", 35), Ingredient("Бананы", "2 шт", 65)), listOf("Отварите рис до мягкости.", "Подавайте с нарезанным бананом."), setOf("Плита","Без мяса","Без молочного","Без орехов","Без глютена")),
    Dish("Салаты", "Салат с курицей и овощами", "Свежий, сытный и простой", listOf(Ingredient("Куриное филе", "300 г", 170), Ingredient("Огурцы", "2 шт", 90), Ingredient("Помидоры", "2 шт", 100)), listOf("Приготовьте курицу до готовности.", "Нарежьте овощи и смешайте с курицей."), setOf("Без орехов","Без глютена","Без молочного")),
    Dish("Салаты", "Салат из капусты и моркови", "Хрустящий салат на каждый день", listOf(Ingredient("Капуста", "500 г", 45), Ingredient("Морковь", "2 шт", 35)), listOf("Нашинкуйте капусту и натрите морковь.", "Помните овощи руками, заправьте маслом."), setOf("Без мяса","Без молочного","Без орехов","Без глютена")),
    Dish("Салаты", "Свекольный салат с чесноком", "Простая бюджетная закуска", listOf(Ingredient("Свёкла", "3 шт", 65), Ingredient("Чеснок", "1 головка", 15)), listOf("Отварите или запеките свёклу и остудите.", "Натрите, добавьте чеснок и масло."), setOf("Без мяса","Без молочного","Без орехов","Без глютена")),
    Dish("Салаты", "Винегрет домашний", "Овощной салат с фасолью", listOf(Ingredient("Свёкла", "2 шт", 45), Ingredient("Картофель", "3 шт", 40), Ingredient("Морковь", "2 шт", 30), Ingredient("Фасоль", "1 банка", 75)), listOf("Отварите свёклу, картофель и морковь.", "Нарежьте кубиками, добавьте фасоль и масло."), setOf("Без мяса","Без молочного","Без орехов","Без глютена")),
    Dish("Салаты", "Огуречный салат с зеленью", "Лёгкая свежая закуска", listOf(Ingredient("Огурцы", "3 шт", 110), Ingredient("Зелень", "1 пучок", 35)), listOf("Нарежьте огурцы и зелень.", "Заправьте растительным маслом и посолите."), setOf("Без мяса","Без молочного","Без орехов","Без глютена")),
    Dish("Горячее", "Запечённая курица с картофелем", "Румяное домашнее горячее", listOf(Ingredient("Куриные бёдра", "600 г", 280), Ingredient("Картофель", "800 г", 85), Ingredient("Лук", "2 шт", 35)), listOf("Разогрейте духовку до 200 °C.", "Выложите курицу, картофель и лук в форму.", "Запекайте 45–55 минут."), setOf("Духовка","Без молочного","Без орехов","Без глютена")),
    Dish("Горячее", "Гречка с овощами", "Недорогой гарнир или самостоятельное блюдо", listOf(Ingredient("Гречка", "400 г", 75), Ingredient("Морковь", "2 шт", 30), Ingredient("Лук", "1 шт", 18)), listOf("Промойте гречку и отварите до готовности.", "Обжарьте лук с морковью и смешайте с крупой."), setOf("Плита","Без мяса","Без молочного","Без орехов","Без глютена")),
    Dish("Горячее", "Макароны с томатным соусом", "Доступный ужин за 20 минут", listOf(Ingredient("Макароны", "400 г", 55), Ingredient("Томатная паста", "1 уп.", 35), Ingredient("Лук", "1 шт", 18)), listOf("Отварите макароны.", "Потушите лук с томатной пастой и смешайте."), setOf("Плита","Без мяса","Без молочного","Без орехов")),
    Dish("Горячее", "Картофельная запеканка", "Простое сытное блюдо", listOf(Ingredient("Картофель", "1 кг", 95), Ingredient("Яйца", "2 шт", 28), Ingredient("Лук", "1 шт", 18)), listOf("Натрите картофель и смешайте с яйцами и луком.", "Запекайте 35 минут при 190 °C."), setOf("Духовка","Без орехов","Без глютена")),
    Dish("Горячее", "Рис с овощами на сковороде", "Бюджетное блюдо без мяса", listOf(Ingredient("Рис", "300 г", 50), Ingredient("Морковь", "1 шт", 15), Ingredient("Замороженные овощи", "300 г", 80)), listOf("Отварите рис почти до готовности.", "Обжарьте овощи, добавьте рис и прогрейте."), setOf("Плита","Без мяса","Без молочного","Без орехов","Без глютена")),
    Dish("Десерты / напитки", "Яблоки, запечённые с мёдом", "Лёгкий сезонный десерт", listOf(Ingredient("Яблоки", "3 шт", 140), Ingredient("Мёд", "50 г", 80)), listOf("Удалите сердцевину яблок.", "Добавьте немного мёда и запекайте 20 минут при 180 °C."), setOf("Духовка","Без молочного","Без орехов","Без глютена")),
    Dish("Десерты / напитки", "Банановый десерт", "Сладкое угощение без выпечки", listOf(Ingredient("Бананы", "3 шт", 100), Ingredient("Печенье", "1 уп.", 60)), listOf("Разомните бананы вилкой.", "Подавайте с крошкой печенья."), setOf("Без орехов")),
    Dish("Десерты / напитки", "Компот из сухофруктов", "Домашний напиток на всю семью", listOf(Ingredient("Сухофрукты", "200 г", 100), Ingredient("Сахар", "100 г", 12)), listOf("Промойте сухофрукты и залейте водой.", "Варите 20 минут, добавьте сахар и остудите."), setOf("Плита","Без мяса","Без молочного","Без орехов","Без глютена")),
    Dish("Десерты / напитки", "Морковные маффины", "Домашняя выпечка к чаю", listOf(Ingredient("Морковь", "2 шт", 30), Ingredient("Мука", "200 г", 35), Ingredient("Яйца", "2 шт", 28)), listOf("Натрите морковь и смешайте с яйцами и мукой.", "Разложите в формочки и выпекайте 20 минут."), setOf("Духовка","Без орехов"))
)

@Composable
fun MenuApp() {
    val context = LocalContext.current
    val prefs = remember { context.getSharedPreferences("menu_budget", Context.MODE_PRIVATE) }
    var step by remember { mutableIntStateOf(0) }
    var generation by remember { mutableIntStateOf(prefs.getInt("generation", 0)) }
    var scenario by remember { mutableStateOf(scenarios[0].first) }
    var shop by remember { mutableStateOf(shops[0].first) }
    var budgetText by remember { mutableStateOf("5000") }
    var adults by remember { mutableIntStateOf(2) }
    var children by remember { mutableIntStateOf(0) }
    val equipment = remember { mutableStateListOf<String>().apply { addAll(listOf("Плита", "Духовка")) } }
    val banned = remember { mutableStateListOf<String>() }
    var custom by remember { mutableStateOf("") }
    var generated by remember { mutableStateOf(false) }
    val budget = budgetText.toIntOrNull()?.coerceAtLeast(200) ?: 5000
    val excluded = (banned + custom.split(",").map { it.trim() }.filter { it.isNotBlank() }).toSet()
    val menu = remember(scenario, equipment.toList(), excluded, generation, shop, adults, children, budget) { makeMenu(equipment.toSet(), excluded, scenario, generation, shop, adults + children, budget) }
    val products = remember(menu) { menu.flatMap { it.ingredients }.groupBy { it.name }.map { (name, items) -> Product(name, items.joinToString(" + ") { it.amount }.distinctAmounts(), items.sumOf { it.cost }) } }
    var checked by remember { mutableStateOf(prefs.getStringSet("checked", emptySet())?.toSet() ?: emptySet()) }
    var saved by remember { mutableStateOf(prefs.getString("saved", "").orEmpty().isNotBlank()) }
    val total = products.sumOf { it.price }
    BackHandler(enabled = step > 0) { step = if (step == 6) 5 else step - 1 }
    MaterialTheme(colorScheme = lightColorScheme(primary = Forest, surface = Color.White)) {
        Box(Modifier.fillMaxSize().background(Forest)) {
            Column(Modifier.fillMaxSize().systemBarsPadding().padding(horizontal = 22.dp)) {
                Spacer(Modifier.height(16.dp))
                Row(verticalAlignment = Alignment.CenterVertically) {
                    Text("🍋", fontSize = 25.sp); Spacer(Modifier.width(10.dp))
                    Column(Modifier.weight(1f)) { Text("МЕНЮ & БЮДЖЕТ", color = Color.White, fontSize = 13.sp, fontWeight = FontWeight.Bold, letterSpacing = 1.4.sp); Text(if(step < 6) "Планируем вкусно и разумно" else "Ваш план готов", color = Color.White.copy(.65f), fontSize = 12.sp) }
                    if (step > 0) TextButton(onClick = { step = if(step == 6) 5 else step - 1 }) { Text("‹ Назад", color = Color.White) }
                }
                Spacer(Modifier.height(18.dp))
                if (step < 6) {
                    Row(verticalAlignment = Alignment.CenterVertically) { Text("${step + 1}", color = Yellow, fontWeight = FontWeight.Bold, fontSize = 12.sp); Spacer(Modifier.width(10.dp)); Box(Modifier.weight(1f).height(5.dp).clip(CircleShape).background(Color.White.copy(.18f))) { Box(Modifier.fillMaxWidth((step + 1) / 6f).fillMaxHeight().clip(CircleShape).background(Brush.horizontalGradient(listOf(Yellow, Orange)))) }; Spacer(Modifier.width(10.dp)); Text("6", color = Color.White.copy(.65f), fontSize = 12.sp) }
                }
                Spacer(Modifier.height(16.dp))
                AnimatedContent(targetState = step, modifier = Modifier.weight(1f), transitionSpec = { (slideInHorizontally { it / 5 } + fadeIn()).togetherWith(slideOutHorizontally { -it / 5 } + fadeOut()) }, label = "wizard") { page ->
                    when(page) {
                        0 -> ScenarioStep(scenario) { scenario = it; haptic(context) }
                        1 -> ShopStep(shop) { shop = it; haptic(context) }
                        2 -> PeopleStep(budgetText, { budgetText = it.filter(Char::isDigit).take(7) }, budget, adults, { adults = it }, children, { children = it })
                        3 -> MultiStep("Какая техника есть?", "Отметьте доступное — подберём подходящие рецепты.", appliances, equipment.toSet()) { toggle(equipment, it); haptic(context) }
                        4 -> Column(Modifier.fillMaxWidth().fillMaxHeight()) { MultiStep("Исключения и аллергены", "Уберём нежелательные ингредиенты из меню.", exclusions, banned.toSet()) { toggle(banned, it); haptic(context) }; Spacer(Modifier.height(10.dp)); OutlinedTextField(custom, { custom = it }, Modifier.fillMaxWidth(), label = { Text("Своё исключение") }, placeholder = { Text("Например: грибы, сельдерей") }, shape = RoundedCornerShape(18.dp), singleLine = true, colors = fieldColors()) }
                        5 -> LoadingScreen { generated = true; generation += 1; prefs.edit().putInt("generation", generation).apply(); step = 6 }
                        else -> ResultScreen(scenario, shop, menu, products, total, budget, checked, { item -> checked = checked.toMutableSet().apply { if(contains(item)) remove(item) else add(item) }; prefs.edit().putStringSet("checked", checked).apply() }, saved, { saved = true; prefs.edit().putString("saved", snapshot(scenario, shop, budget, menu)).apply() })
                    }
                }
                if (step != 6) {
                    Spacer(Modifier.height(12.dp))
                    GradientButton(if(step == 5) "СОБРАТЬ МОЁ МЕНЮ  ✨" else "ДАЛЬШЕ   →") {
                        if(step == 5) { step = 5 } else step++
                        haptic(context)
                    }
                    Spacer(Modifier.height(12.dp))
                }
            }
        }
    }
}

private fun makeMenu(equipment: Set<String>, excluded: Set<String>, scenario: String, generation: Int, shop: String, people: Int, budget: Int): List<Dish> {
    val shopFactor = when (shop) { "Светофор", "Чижик", "Дикси", "Пятёрочка", "Магнит" -> 0.92; "ВкусВилл" -> 1.12; else -> 1.0 }
    val peopleFactor = (0.65 + people.coerceIn(1, 8) * 0.175).coerceIn(0.82, 2.05)
    val seed = 31 * generation + scenario.hashCode() + shop.hashCode() * 7 + people * 13 + budget * 17
    val filtered = recipeBook.filter { dish ->
        dish.tags.none { tag -> excluded.any { it.equals(tag, true) || (it.contains("молоч", true) && tag == "Без молочного") || (it.contains("мяс", true) && tag == "Без мяса") || (it.contains("глют", true) && tag == "Без глютена") || (it.contains("орех", true) && tag == "Без орехов") || (it.contains("яйц", true) && tag == "Без яиц") } } &&
            dish.tags.none { it in appliances && it !in equipment }
    }.map { dish -> dish.copy(ingredients = dish.ingredients.map { ingredient -> ingredient.copy(cost = (ingredient.cost * shopFactor * peopleFactor).toInt().coerceAtLeast(1)) }) }
    val candidates = if (filtered.isNotEmpty()) filtered else recipeBook.filter { dish -> dish.tags.none { it in appliances && it !in equipment } }
    val categories = listOf("Завтраки", "Салаты", "Горячее", "Десерты / напитки")
    val rotated = categories.drop(Math.floorMod(seed, categories.size)).toMutableList().also { it.addAll(categories.take(Math.floorMod(seed, categories.size))) }
    val result = mutableListOf<Dish>()
    var spent = 0
    rotated.forEachIndexed { index, category ->
        val options = candidates.filter { it.category == category }.shuffled(kotlin.random.Random(seed + index * 997))
        val choice = options.firstOrNull { dish -> spent + dish.ingredients.sumOf { it.cost } <= budget }
        if (choice != null && result.none { it.title == choice.title }) {
            result.add(choice)
            spent += choice.ingredients.sumOf { it.cost }
        }
    }
    if (result.isEmpty()) candidates.minByOrNull { it.ingredients.sumOf { ingredient -> ingredient.cost } }?.let { result.add(it) }
    return result
}

@Composable private fun ScenarioStep(selected: String, onSelect: (String)->Unit) {
Column(Modifier.fillMaxSize()) {
        Heading("Что планируем?", "Выберите формат — меню подстроится под ваш повод.")
        LazyColumn(verticalArrangement = Arrangement.spacedBy(11.dp), contentPadding = PaddingValues(bottom = 8.dp)) { items(scenarios) { (title, emoji) -> ChoiceCard(title, emoji, selected == title, "") { onSelect(title) } } }
    }
}
@Composable private fun ShopStep(selected: String, onSelect: (String)->Unit) {
    Column(Modifier.fillMaxSize()) { Heading("Где покупаем?", "Укажите магазин для примерного расчёта цен.")
        LazyColumn { items(shops.chunked(2)) { row -> Row(horizontalArrangement = Arrangement.spacedBy(10.dp), modifier = Modifier.fillMaxWidth()) { row.forEach { (name, price) -> Box(Modifier.weight(1f)) { ChoiceCard(name, name.take(1), selected == name, price) { onSelect(name) } }; }; if(row.size == 1) Spacer(Modifier.weight(1f)) }; Spacer(Modifier.height(10.dp)) } }
    }
}
@Composable private fun PeopleStep(text:String, onText:(String)->Unit, budget:Int, adults:Int, setAdults:(Int)->Unit, kids:Int, setKids:(Int)->Unit) {
    Column(Modifier.fillMaxSize()) { Heading("Сколько закладываем?", "Настроим количество продуктов на вашу компанию.")
        Surface(Modifier.fillMaxWidth(), shape=RoundedCornerShape(22.dp), color=Color.White) { Column(Modifier.padding(18.dp)) {
            Text("Бюджет", color=Muted, fontSize=13.sp); Row(verticalAlignment=Alignment.CenterVertically) { OutlinedTextField(text, onText, Modifier.weight(1f), keyboardOptions=KeyboardOptions(keyboardType=KeyboardType.Number), prefix={ Text("₽ ") }, singleLine=true, shape=RoundedCornerShape(14.dp), colors=fieldColors()); Text(" рублей", color=Muted, fontSize=13.sp) }
            Slider(value=budget.coerceIn(200,50000).toFloat(), onValueChange={ onText(it.toInt().toString()) }, valueRange=200f..50000f, colors=SliderDefaults.colors(thumbColor=Orange, activeTrackColor=Orange))
            Row(Modifier.fillMaxWidth(), horizontalArrangement=Arrangement.SpaceBetween) { Text("200 ₽", color=Muted, fontSize=11.sp); Text("50 000 ₽", color=Muted, fontSize=11.sp) }
        } }
        Spacer(Modifier.height(14.dp)); PersonCounter("Взрослые", "🧑", adults, setAdults); Spacer(Modifier.height(10.dp)); PersonCounter("Дети", "🧒", kids, setKids)
    }
}
@Composable private fun PersonCounter(title:String, icon:String, count:Int, update:(Int)->Unit) {
    Surface(Modifier.fillMaxWidth(), shape=RoundedCornerShape(20.dp), color=Color.White) { Row(Modifier.padding(horizontal=18.dp, vertical=15.dp), verticalAlignment=Alignment.CenterVertically) { Text(icon, fontSize=25.sp); Spacer(Modifier.width(14.dp)); Text(title, Modifier.weight(1f), color=Ink, fontWeight=FontWeight.SemiBold); RoundControl("−") { update((count-1).coerceAtLeast(if(title=="Взрослые") 1 else 0)) }; Text(" $count ", color=Ink, fontWeight=FontWeight.Bold); RoundControl("+") { update((count+1).coerceAtMost(12)) } } }
}
@Composable private fun MultiStep(title:String, subtitle:String, choices:List<String>, selected:Set<String>, onToggle:(String)->Unit) {
    Column(Modifier.fillMaxSize()) { Heading(title, subtitle); LazyColumn(verticalArrangement=Arrangement.spacedBy(10.dp), contentPadding=PaddingValues(bottom=8.dp)) { items(choices.chunked(2)) { row -> Row(horizontalArrangement=Arrangement.spacedBy(10.dp)) { row.forEach { item -> Box(Modifier.weight(1f)) { ChoiceCard(item, if(selected.contains(item)) "✓" else "＋", selected.contains(item), "") { onToggle(item) } } }; if(row.size==1) Spacer(Modifier.weight(1f)) } } } }
}
@Composable private fun ChoiceCard(title:String, icon:String, active:Boolean, detail:String, onClick:()->Unit) {
    Surface(Modifier.fillMaxWidth().heightIn(min=72.dp).clickable { onClick() }, shape=RoundedCornerShape(20.dp), color=if(active) Color(0xFFFFF4D7) else Color.White, border=BorderStroke(if(active) 2.dp else 1.dp, if(active) Orange else Color.White.copy(.4f)), shadowElevation=if(active) 3.dp else 0.dp) {
        Row(Modifier.padding(horizontal=14.dp, vertical=13.dp), verticalAlignment=Alignment.CenterVertically) { Box(Modifier.size(38.dp).clip(RoundedCornerShape(13.dp)).background(if(active) Orange.copy(.17f) else Color(0xFFF1F5F2)), contentAlignment=Alignment.Center) { Text(icon, color=if(active) Orange else Forest, fontSize=18.sp, fontWeight=FontWeight.Bold) }; Spacer(Modifier.width(10.dp)); Column(Modifier.weight(1f)) { Text(title, color=Ink, fontSize=14.sp, fontWeight=FontWeight.SemiBold); if(detail.isNotBlank()) Text(detail, color=Muted, fontSize=12.sp) }; if(active) Text("✓", color=Orange, fontWeight=FontWeight.Bold) }
    }
}
@Composable private fun Heading(title:String, subtitle:String) { Column(Modifier.padding(bottom=16.dp)) { Text(title, color=Color.White, fontSize=25.sp, fontWeight=FontWeight.Bold, lineHeight=30.sp); Spacer(Modifier.height(5.dp)); Text(subtitle, color=Color.White.copy(.7f), fontSize=14.sp, lineHeight=20.sp) } }
@Composable private fun LoadingScreen(onFinish:()->Unit) {
    var index by remember { mutableIntStateOf(0) }; val statuses = listOf("Смотрим цены в выбранном магазине...", "Подбираем закуски и салаты...", "Выбираем горячее...", "Считаем итоговую корзину...")
    LaunchedEffect(Unit) { for(i in statuses.indices) { index=i; delay(1050) }; onFinish() }
    Column(Modifier.fillMaxSize(), horizontalAlignment=Alignment.CenterHorizontally, verticalArrangement=Arrangement.Center) {
        val rotation by rememberInfiniteTransition(label="spin").animateFloat(0f,360f, infiniteRepeatable(tween(1300,easing=LinearEasing)), label="rotation")
        Box(Modifier.size(116.dp).rotate(rotation).border(6.dp, Brush.sweepGradient(listOf(Yellow, Orange, Color.Transparent, Yellow)), CircleShape).padding(15.dp).background(ForestLight, CircleShape), contentAlignment=Alignment.Center) { Text("🥣", fontSize=42.sp) }
        Spacer(Modifier.height(30.dp)); Text("Собираем ваше меню", color=Color.White, fontSize=23.sp, fontWeight=FontWeight.Bold); Spacer(Modifier.height(12.dp)); Text(statuses[index], color=Color.White.copy(.75f), fontSize=14.sp)
        Spacer(Modifier.height(24.dp)); LinearProgressIndicator(progress={ (index+1)/4f }, Modifier.fillMaxWidth(.68f).height(6.dp).clip(CircleShape), color=Yellow, trackColor=Color.White.copy(.18f))
    }
}
@Composable private fun ResultScreen(scenario:String, shop:String, menu:List<Dish>, products:List<Product>, total:Int, budget:Int, checked:Set<String>, onCheck:(String)->Unit, saved:Boolean, onSave:()->Unit) {
    Column(Modifier.fillMaxSize()) {
        Row(verticalAlignment=Alignment.CenterVertically) { Column(Modifier.weight(1f)) { Text("Ваш план готов!", color=Color.White, fontSize=24.sp, fontWeight=FontWeight.Bold); Text("$scenario · $shop", color=Color.White.copy(.68f), fontSize=13.sp) }; TextButton(onClick=onSave) { Text(if(saved) "✓ Сохранено" else "♧ Сохранить", color=Yellow) } }
        Spacer(Modifier.height(10.dp))
        Surface(Modifier.fillMaxWidth(), shape=RoundedCornerShape(20.dp), color=if(total<=budget) Color(0xFFE9F8EF) else Color(0xFFFFEAE4)) { Column(Modifier.padding(15.dp)) { Row(verticalAlignment=Alignment.CenterVertically) { Text("Корзина", color=Ink, fontWeight=FontWeight.Bold, fontSize=17.sp, modifier=Modifier.weight(1f)); Text("$total ₽", color=if(total<=budget) Forest else Color(0xFFB74C2C), fontWeight=FontWeight.Bold, fontSize=21.sp) }; Text("Бюджет ${budget} ₽ · ${if(total<=budget) "в пределах бюджета" else "выше бюджета на ${total-budget} ₽"}", color=Muted, fontSize=12.sp) } }
        Spacer(Modifier.height(10.dp))
        LazyColumn(verticalArrangement=Arrangement.spacedBy(10.dp), contentPadding=PaddingValues(bottom=8.dp)) {
            items(menu) { dish -> Surface(Modifier.fillMaxWidth(), shape=RoundedCornerShape(18.dp), color=Color.White) { Column(Modifier.padding(14.dp)) { Text(dish.category.uppercase(), color=Orange, fontSize=10.sp, fontWeight=FontWeight.Bold, letterSpacing=1.sp); Spacer(Modifier.height(4.dp)); Text(dish.title, color=Ink, fontSize=16.sp, fontWeight=FontWeight.Bold); Text(dish.description, color=Muted, fontSize=12.sp); Spacer(Modifier.height(8.dp)); Text("КАК ГОТОВИТЬ", color=Forest, fontSize=10.sp, fontWeight=FontWeight.Bold); dish.recipe.forEachIndexed { i, line -> Text("${i+1}. $line", color=Ink, fontSize=12.sp, lineHeight=17.sp, modifier=Modifier.padding(top=3.dp)) } } } }
            item { Row(verticalAlignment=Alignment.CenterVertically) { Text("Список покупок", color=Color.White, fontWeight=FontWeight.Bold, fontSize=19.sp, modifier=Modifier.weight(1f)); Text("${checked.size}/${products.size}", color=Color.White.copy(.65f), fontSize=12.sp) } }
            items(products) { product -> Surface(Modifier.fillMaxWidth().clickable { onCheck(product.name) }, shape=RoundedCornerShape(14.dp), color=Color.White) { Row(Modifier.padding(horizontal=14.dp, vertical=11.dp), verticalAlignment=Alignment.CenterVertically) { Checkbox(checked.contains(product.name), { onCheck(product.name) }, colors=CheckboxDefaults.colors(checkedColor=Forest)); Column(Modifier.weight(1f)) { Text(product.name, color=if(checked.contains(product.name)) Muted else Ink, fontWeight=FontWeight.SemiBold, fontSize=13.sp, textDecoration=if(checked.contains(product.name)) androidx.compose.ui.text.style.TextDecoration.LineThrough else null); Text(product.amount, color=Muted, fontSize=11.sp) }; Text("${product.price} ₽", color=Ink, fontWeight=FontWeight.Bold, fontSize=13.sp) } } }
            item { Text("Цены ориентировочные и могут отличаться в магазине. Расчёт работает офлайн.", color=Color.White.copy(.55f), fontSize=11.sp, modifier=Modifier.padding(vertical=4.dp)) }
        }
    }
}
@Composable private fun GradientButton(text:String, onClick:()->Unit) { Box(Modifier.fillMaxWidth().height(58.dp).clip(RoundedCornerShape(20.dp)).background(Brush.horizontalGradient(listOf(Yellow, Orange, Color(0xFFFF653E))).also { }).clickable { onClick() }, contentAlignment=Alignment.Center) { Text(text, color=Color(0xFF442714), fontWeight=FontWeight.ExtraBold, fontSize=15.sp, letterSpacing=.7.sp) } }
@Composable private fun RoundControl(text:String, onClick:()->Unit) { Box(Modifier.size(38.dp).clip(CircleShape).background(Color(0xFFF1F5F2)).clickable { onClick() }, contentAlignment=Alignment.Center) { Text(text, color=Forest, fontSize=21.sp, fontWeight=FontWeight.Bold) } }
@Composable private fun fieldColors() = OutlinedTextFieldDefaults.colors(focusedBorderColor=Orange, unfocusedBorderColor=Color(0xFFDCE5DF), focusedLabelColor=Forest, cursorColor=Forest)
private fun toggle(list: androidx.compose.runtime.snapshots.SnapshotStateList<String>, value:String) { if(list.contains(value)) list.remove(value) else list.add(value) }
private fun haptic(context:Context) { runCatching { val vibrator=context.getSystemService(Context.VIBRATOR_SERVICE) as Vibrator; if(android.os.Build.VERSION.SDK_INT>=26) vibrator.vibrate(VibrationEffect.createOneShot(25, VibrationEffect.DEFAULT_AMPLITUDE)) else @Suppress("DEPRECATION") vibrator.vibrate(25) } }
private fun String.distinctAmounts() = split(" + ").distinct().joinToString(" + ")
private fun snapshot(scenario:String, shop:String, budget:Int, menu:List<Dish>) = JSONObject().put("scenario",scenario).put("shop",shop).put("budget",budget).put("dishes",JSONArray(menu.map { it.title })).toString()
