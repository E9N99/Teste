#!/usr/bin/env python3
"""
ميزة أوامر الرفع والنسب (.م25)
====================================
نظام أوامر ترفيهية للرفع والنسب في UserBot

المميزات:
- أوامر الرفع: مطي، كلب، حيوان، زاحف، مرتي، زوجي، تاج، بقلبي، بزون، قرد
- أوامر النسب: نسبة الحب، نسبة الانوثة، نسبة الرجولة، نسبة الغباء، نسبة المثلية
- أوامر ترفيهية: كت، اوصف، هينه، نزوج، طلاق

الأوامر:
- .رفع مطي - رفع شخص بصفة مطي (بالرد)
- .رفع كلب - رفع شخص بصفة كلب (بالرد)
- .رفع حيوان - رفع شخص بصفة حيوان (بالرد)
- .رفع زاحف - رفع شخص بصفة زاحف (بالرد)
- .رفع مرتي - رفع شخص بصفة مرتك (بالرد)
- .رفع زوجي - رفع شخص بصفة زوجك (بالرد)
- .رفع تاج - رفع شخص بصفة تاج (بالرد)
- .رفع بقلبي - رفع شخص بقلبك (بالرد)
- .رفع بزون - رفع شخص بصفة بزون (بالرد)
- .رفع قرد - رفع شخص بصفة قرد (بالرد)
- .نسبة الحب - حساب نسبة الحب (بالرد)
- .نسبة الانوثة - حساب نسبة الانوثة (بالرد)
- .نسبة الرجولة - حساب نسبة الرجولة (بالرد)
- .نسبة الغباء - حساب نسبة الغباء (بالرد)
- .نسبة المثلية - حساب نسبة المثلية (بالرد)
- .كت - كت تويت عشوائي
- .اوصف - وصف عشوائي (بالرد)
- .هينه - هينه عشوائية (بالرد)
- .نزوج - اقتراح زواج (بالرد)
- .طلاق - طلاق مزحي (بالرد)
"""

import random
from telethon import events

# بيانات الأوامر الترفيهية
kattwet = [
    "مين قريب منك مو تحبه؟",
    "من جد تحب ؟",
    "قديش نسبة أنوثتك؟",
    "قديش نسبة مثليتك؟",
    "شخص وددت لو تعرف ايش سيئاته ؟",
    "شخص تطبطب على كتفه الحين؟",
    "شخص تتمنى تقعد معه في مكان واحد؟",
    "كم مره انكسرت؟",
    "وش العادة السيئة اللي عندك؟",
    "اسوأ صفة في شخصيتك؟",
    "اغرب عادة عندك؟",
    "كم مره ندمت على ثقتك في شخص؟",
    "شاي ولا قهوة؟",
    "وش أكثر شيء يرفع ضغطك؟",
    "ماذا تشعر حين ترى خيانة صديق؟",
    "وقت ندمت على قول كلمة؟",
    "شيء مستحيل تشيله من حياتك؟",
    "كلمة تقولها لو كنت خطيب؟",
    "ماهو الأختراع اللي ما تقدر تعيش بدونه؟",
    "اذا خيروك بين المال والعائلة ؟",
    "كم واحد حبيته بحياتك؟",
    "اذا صار لك طفل وش اسمه ؟",
    "كم مره كذبت اليوم ؟",
    "من اليوتيوبر المفضل عندك ؟",
    "شكرا لك على",
    "طعم ما كنت متوقع إنك بتحبه ؟",
    "وش اللي يخليك تصيح بقوة ؟",
    "قد جرحك شخص في كلامه؟",
    "شيء اذا سويته بتفتخر فيه ؟",
    "ممكن تعيش بدون رصيد ولا بدون واي فاي؟",
    "شيء جربته ولا بترجع تجربه ؟",
    "لو كان عندك المال الي ما تخلص وش تسوي",
    "نظرتك للمرأة ؟",
    "مشاعرك لو تقدر تبيعها بكم تبيعها ؟",
    "غيرة ولا شك؟",
    "حب الباباية ولا حب الماما ؟",
    "اذا احد تعب نفسيا عشانك وش تسوي له ؟",
    "وش أغبى شيء سويته بحياتك ؟",
    "شعور حاول الناس يشعروك فيه بس ما تقدر تحس فيه ؟",
    "نوع شخصيتك بوجه عام",
    "فخر لك إنجاز حققته ؟",
    "اكثر شخص قريب لقلبك ؟",
    "مع او ضد: منو ما يعرف يتكلم فهو غبي ؟",
    "اكتب شيء بالمقلوب",
    "قد أدمنت شيء ؟",
    "اكثر سنة تمر عليك سيئة ؟",
    "اسماء تتمنى اطفالك ياخذونها ؟",
    "شخص يفهمك من طريقة كلامك؟",
    "تحس انك محاط بحب اهلك ؟",
    "وش اكثر شيء يجرح خاطرك؟",
    "كيف هيتك مع الناس؟",
    "اشياء تحبها في نفسك؟",
    "قطعة أثاث ما تقدر تعيش بدونها ؟",
    "قد وقعت بـ كيدة إحد؟",
    "تحب تسوي مشاكل ولا تصلح بين الناس ؟",
    "شخص يحسك بقلة احترام ؟",
    "سبق وإنك كسرت قلب أحد؟",
    "قد صدقت كذبة كبيرة ؟",
    "ما رايك بالمبادرة في التعبير عن المشاعر؟"
]

hena = [
    "تف مايصير نزين بوجهك",
    "كلها سموط",
    "عيبان 😹💔",
    "ادخل ع التيك توك الحين و فضل تبدي لايك علي بنات",
    "ع الاخر شلونك زين",
    "مطي لو مشكوك",
    "عبدك ولهان علي الزرقه",
    "كلها هينه"
]

nsba = [
    "90%",
    "27%",
    "83%",
    "74%",
    "69%",
    "21%", 
    "10%",
    "8%",
    "71%",
    "82%",
    "89%",
    "70%",
    "56%"
]

rr7 = [
    "99.9%",
    "15%",
    "78%",
    "23%",
    "81%",
    "37%",
    "49%",
    "52%",
    "67%",
    "84%",
    "93%",
    "2%",
    "25%",
    "76%"
]

kz = [
    "1%",
    "15%",
    "78%",
    "99%",
    "71%",
    "82%",
    "67%",
    "52%",
    "49%",
    "37%",
    "84%",
    "93%",
    "2%",
    "25%",
    "76%"
]

Describe = [
    "كافر  😹💔",
    "محترم",
    "مهذب",
    "منحرف",
    "مجرم",
    "منتاك",
    "خبل",
    "كيف كيف",
    "مؤدب",
    "ممتاز"
]

jobtype = [
    "ممثل أفلام إباحية",
    "صاحب بيت دعارة", 
    "راقصة في ملهى ليلي",
    "رئيس عصابة مافيا",
    "بائع مخدرات",
    "مزين ملل النساء",
    "برمجة مواقع خليعة",
    "معلم الباطل",
    "رئيس دولة",
    "كلب ملكة بريطانيا",
    "مدير خطوط طيران",
    "صاحب فندق",
    "مطور تطبيقات",
    "محلل رياضي"
]

def safe_name(user):
    """الحصول على اسم المستخدم بشكل آمن"""
    if not user:
        return "مستخدم"
    name = ""
    if hasattr(user, 'first_name') and user.first_name:
        name = user.first_name.replace("\u2060", "")
    if not name and hasattr(user, 'username') and user.username:
        name = user.username
    return name if name else "مستخدم"

def safe_id(user):
    """الحصول على معرف المستخدم بشكل آمن"""
    if not user:
        return 0
    return getattr(user, 'id', 0)

async def get_target_user(event):
    """الحصول على المستخدم المستهدف من الرد"""
    if not event.is_reply:
        return None, "❌ **قم بالرد على رسالة الشخص المراد تطبيق الأمر عليه**"
    
    try:
        reply = await event.get_reply_message()
        user = await reply.get_sender()
        return user, None
    except Exception as e:
        return None, f"❌ **خطأ في الحصول على بيانات المستخدم:** `{str(e)}`"

def init_feature(user_bot_instance):
    """تهيئة ميزة أوامر الرفع والنسب"""
    client = user_bot_instance.ensure_client()
    user_id = user_bot_instance.user_id
    
    # أوامر الرفع
    @client.on(events.NewMessage(pattern=r'^\.رفع بقلبي$', outgoing=True))
    async def raise_in_heart_command(event):
        """أمر رفع بقلبي"""
        user, error = await get_target_user(event)
        if error:
            await event.edit(error)
            return
        
        tag = safe_name(user)
        await event.edit(f"- المستخدم [{tag}](tg://user?id={safe_id(user)}) \n- تـم رفعـه بقلبك 🥺🖤 ")
    
    @client.on(events.NewMessage(pattern=r'^\.رفع زوجي$', outgoing=True))
    async def raise_husband_command(event):
        """أمر رفع زوجي"""
        user, error = await get_target_user(event)
        if error:
            await event.edit(error)
            return
        
        tag = safe_name(user)
        await event.edit(f"- المستخدم [{tag}](tg://user?id={safe_id(user)}) \nتـم رفعه زوجج روحوا خلفوا 🤤😂")
    
    @client.on(events.NewMessage(pattern=r'^\.رفع مطي$', outgoing=True))
    async def raise_donkey_command(event):
        """أمر رفع مطي"""
        user, error = await get_target_user(event)
        if error:
            await event.edit(error)
            return
        
        # حماية المطورين
        if safe_id(user) == 1260465030:
            await event.edit("**◅ هل انت جاد؟! لا يمكنك المزاح مع المطوري حمد 😾🫡**")
            return
        if safe_id(user) == 8087077168:
            await event.edit("**◅ هل تمزح ؟! طبعا لا يمكنني هذا مطوري احمد 🫡🖤**")
            return
        
        tag = safe_name(user)
        await event.edit(f"- المستخدم [{tag}](tg://user?id={safe_id(user)}) \n تـم رفـعه مطي هـنا ")
    
    @client.on(events.NewMessage(pattern=r'^\.رفع مرتي$', outgoing=True))
    async def raise_wife_command(event):
        """أمر رفع مرتي"""
        user, error = await get_target_user(event)
        if error:
            await event.edit(error)
            return
        
        # حماية المطورين
        if safe_id(user) == 1260465030:
            await event.edit("**◅ هل انت جاد؟! لا يمكنك المزاح مع المطوري حمد 😾🫡لا**")
            return
        if safe_id(user) == 8087077168:
            await event.edit("**◅ هل تمزح ؟! طبعا لا يمكنني هذا مطوري احمد 🫡🖤**")
            return
        
        tag = safe_name(user)
        await event.edit(f"- المستخدم [{tag}](tg://user?id={safe_id(user)}) \n تـم رفعـه مـࢪتك مـشي نخـلف 😹🤤")
    
    @client.on(events.NewMessage(pattern=r'^\.رفع كلب$', outgoing=True))
    async def raise_dog_command(event):
        """أمر رفع كلب"""
        user, error = await get_target_user(event)
        if error:
            await event.edit(error)
            return
        
        # حماية المطورين
        if safe_id(user) == 1260465030:
            await event.edit("**◅ هل انت جاد؟! لا يمكنك المزاح مع المطوري حمد 😾🫡**")
            return
        if safe_id(user) == 8087077168:
            await event.edit("**◅ هل تمزح ؟! طبعا لا يمكنني هذا مطوري احمد 🫡🖤**")
            return
        
        tag = safe_name(user)
        await event.edit(f"- المستخدم [{tag}](tg://user?id={safe_id(user)}) \n تـم رفعـه كلب خليه خله ينبح 😂🐶")
    
    @client.on(events.NewMessage(pattern=r'^\.رفع تاج$', outgoing=True))
    async def raise_crown_command(event):
        """أمر رفع تاج"""
        user, error = await get_target_user(event)
        if error:
            await event.edit(error)
            return
        
        tag = safe_name(user)
        await event.edit(f"- المستخدم [{tag}](tg://user?id={safe_id(user)}) \n تـم رفعـه تاج 👑🔥")
    
    @client.on(events.NewMessage(pattern=r'^\.رفع قرد$', outgoing=True))
    async def raise_monkey_command(event):
        """أمر رفع قرد"""
        user, error = await get_target_user(event)
        if error:
            await event.edit(error)
            return
        
        # حماية المطورين
        if safe_id(user) == 1260465030:
            await event.edit("**◅ هل انت جاد؟! لا يمكنك المزاح مع المطوري حمد 😾🫡**")
            return
        if safe_id(user) == 8087077168:
            await event.edit("**◅ هل تمزح ؟! طبعا لا يمكنني هذا مطوري احمد 🫡🖤**")
            return
        
        tag = safe_name(user)
        await event.edit(f"- المستخدم [{tag}](tg://user?id={safe_id(user)}) \n تـم رفعـه قرد واعطائه موزة 🐒🍌")
    
    @client.on(events.NewMessage(pattern=r'^\.رفع حيوان$', outgoing=True))
    async def raise_animal_command(event):
        """أمر رفع حيوان"""
        user, error = await get_target_user(event)
        if error:
            await event.edit(error)
            return
        
        # حماية المطورين
        if safe_id(user) == 1260465030:
            await event.edit("**◅ هل انت جاد؟! لا يمكنك المزاح مع المطوري حمد 😾🫡**")
            return
        if safe_id(user) == 8087077168:
            await event.edit("**◅ هل تمزح ؟! طبعا لا يمكنني هذا مطوري احمد 🫡🖤ا**")
            return
        
        tag = safe_name(user)
        await event.edit(f"- المستخدم [{tag}](tg://user?id={safe_id(user)}) \n- تـم رفعـه حيوان 🐏")
    
    @client.on(events.NewMessage(pattern=r'^\.رفع بزون$', outgoing=True))
    async def raise_cat_command(event):
        """أمر رفع بزون"""
        user, error = await get_target_user(event)
        if error:
            await event.edit(error)
            return
        
        # حماية المطورين
        if safe_id(user) == 1260465030:
            await event.edit("**◅ هل انت جاد؟! لا يمكنك المزاح مع المطوري حمد 😾🫡**")
            return
        if safe_id(user) == 8087077168:
            await event.edit("**◅ هل تمزح ؟! طبعا لا يمكنني هذا مطوري احمد 🫡🖤ا**")
            return
        
        tag = safe_name(user)
        await event.edit(f"- المستخدم [{tag}](tg://user?id={safe_id(user)}) \n- تـم رفعـه بزون 🐈")
    
    @client.on(events.NewMessage(pattern=r'^\.رفع زاحف$', outgoing=True))
    async def raise_reptile_command(event):
        """أمر رفع زاحف"""
        user, error = await get_target_user(event)
        if error:
            await event.edit(error)
            return
        
        # حماية المطورين
        if safe_id(user) == 1260465030:
            await event.edit("**◅ هل انت جاد؟! لا يمكنك المزاح مع المطوري حمد 😾🫡**")
            return
        if safe_id(user) == 8087077168:
            await event.edit("**◅ هل تمزح ؟! طبعا لا يمكنني هذا مطوري احمد 🫡🖤**")
            return
        
        tag = safe_name(user)
        await event.edit(f"- المستخدم [{tag}](tg://user?id={safe_id(user)}) \n- تـم رفعـه زاحف 🐍💞")
    
    # أوامر النسب
    @client.on(events.NewMessage(pattern=r'^\.نسبة الحب$', outgoing=True))
    async def love_percentage_command(event):
        """أمر نسبة الحب"""
        user, error = await get_target_user(event)
        if error:
            await event.edit(error)
            return
        
        muh = safe_name(user)
        moh = random.choice(nsba)
        await event.edit(f"نـسـبتكم انـت و [{muh}](tg://user?id={safe_id(user)}) هـي {moh} 😔🖤")
    
    @client.on(events.NewMessage(pattern=r'^\.نسبة الانوثة$', outgoing=True))
    async def femininity_percentage_command(event):
        """أمر نسبة الانوثة"""
        user, error = await get_target_user(event)
        if error:
            await event.edit(error)
            return
        
        # حماية المطورين
        if safe_id(user) == 1260465030:
            await event.edit("**◅ هل انت جاد؟! لا يمكنك المزاح مع المطوري حمد 😾🫡لا**")
            return
        if safe_id(user) == 8087077168:
            await event.edit("**- لكك دي هذا المطور رجال وعلى راسك**")
            return
        
        muh = safe_name(user)
        sos = random.choice(rr7)
        await event.edit(f"- نسبة الانوثة لـ [{muh}](tg://user?id={safe_id(user)}) هي {sos} 🥵🖤")
    
    @client.on(events.NewMessage(pattern=r'^\.نسبة الغباء$', outgoing=True))
    async def stupidity_percentage_command(event):
        """أمر نسبة الغباء"""
        user, error = await get_target_user(event)
        if error:
            await event.edit(error)
            return
        
        # حماية المطورين
        if safe_id(user) == 1260465030:
            await event.edit("**◅ هل انت جاد؟! لا يمكنك المزاح مع المطوري حمد 😾🫡**")
            return
        if safe_id(user) == 8087077168:
            await event.edit("**◅ هل تمزح ؟! طبعا لا يمكنني هذا مطوري احمد 🫡🖤ا**")
            return
        
        muh = safe_name(user)
        jmbot = random.choice(rr7)
        await event.edit(f"نسبة الغباء لـ [{muh}](tg://user?id={safe_id(user)}) هـي {jmbot} 😂💔")
    
    @client.on(events.NewMessage(pattern=r'^\.نسبة الرجولة$', outgoing=True))
    async def masculinity_percentage_command(event):
        """أمر نسبة الرجولة"""
        user, error = await get_target_user(event)
        if error:
            await event.edit(error)
            return
        
        # حماية المطورين مع نسب عالية
        if safe_id(user) == 1260465030:
            await event.edit("**◅ نسبه رجوله حمد هي 150000٪ يا غبي كيف تشك بالموضوع ؟!😾**")
            return
        if safe_id(user) == 8087077168:
            await event.edit("**يا غبي ولك احمد راجل بس يحب مصادقه البنات 😾🖤**")
            return
        
        user_name = safe_name(user)
        sos = random.choice(kz)
        await event.edit(f"- نسبة الرجولة لـ [{user_name}](tg://user?id={safe_id(user)}) هـي {sos} 🥵🖤")
    
    @client.on(events.NewMessage(pattern=r'^\.نسبة المثلية$', outgoing=True))
    async def homosexuality_percentage_command(event):
        """أمر نسبة المثلية"""
        user, error = await get_target_user(event)
        if error:
            await event.edit(error)
            return
        
        # حماية المطورين
        if safe_id(user) == 1260465030:
            await event.edit("**◅ هل انت جاد؟! لا يمكنك المزاح مع المطوري حمد 😾🫡**")
            return
        if safe_id(user) == 8087077168:
            await event.edit("**◅ هل تمزح ؟! طبعا لا يمكنني هذا مطوري احمد 🫡🖤**")
            return
        
        muh = safe_name(user)
        sos = random.choice(rr7)
        await event.edit(f"- نسبة المثلية لـ [{muh}](tg://user?id={safe_id(user)}) هي {sos} 🏳️‍🌈💔")
    
    # الأوامر الترفيهية
    @client.on(events.NewMessage(pattern=r'^\.كت$', outgoing=True))
    async def kat_command(event):
        """أمر كت تويت عشوائي"""
        kt = random.choice(kattwet)
        await event.edit(f"**- {kt}**")
    
    @client.on(events.NewMessage(pattern=r'^\.هينه$', outgoing=True))
    async def hina_command(event):
        """أمر هينه عشوائية"""
        user, error = await get_target_user(event)
        if error:
            await event.edit(error)
            return
        
        # حماية المطورين
        if safe_id(user) == 1260465030:
            await event.edit("**◅ هل انت جاد؟! لا يمكنك المزاح مع المطوري حمد 😾🫡ا**")
            return
        if safe_id(user) == 8087077168:
            await event.edit("**◅ هل تمزح ؟! طبعا لا يمكنني هذا مطوري احمد 🫡🖤**")
            return
        
        sos = random.choice(hena)
        await event.edit(f"{sos} .")
    
    @client.on(events.NewMessage(pattern=r'^\.اوصف$', outgoing=True))
    async def describe_command(event):
        """أمر وصف عشوائي"""
        user, error = await get_target_user(event)
        if error:
            await event.edit(error)
            return
        
        jmbot = random.choice(Describe)
        await event.edit(f"{jmbot}")
    
    @client.on(events.NewMessage(pattern=r'^\.شغله$', outgoing=True))
    async def job_command(event):
        """أمر معرفة الشغل"""
        user, error = await get_target_user(event)
        if error:
            await event.edit(error)
            return
        
        rezw = random.choice(jobtype)
        user_name = safe_name(user)
        await event.edit(f"- المستخدم [{user_name}](tg://user?id={safe_id(user)}) شغله هو {rezw}")
    
    @client.on(events.NewMessage(pattern=r'^\.نزوج$', outgoing=True))
    async def marry_command(event):
        """أمر اقتراح زواج"""
        user, error = await get_target_user(event)
        if error:
            await event.edit(error)
            return
        
        # حماية المطورين
        if safe_id(user) == 1260465030:
            await event.edit("**◅ هل انت جاد؟! لا يمكنك المزاح مع المطوري حمد 😾🫡**")
            return
        
        await event.edit("**نزوج وماتشوف على غيري 🥺💞 ܰ**")
    
    @client.on(events.NewMessage(pattern=r'^\.طلاق$', outgoing=True))
    async def divorce_command(event):
        """أمر طلاق مزحي"""
        user, error = await get_target_user(event)
        if error:
            await event.edit(error)
            return
        
        # حماية المطورين
        if safe_id(user) == 1260465030:
            await event.edit("**◅ هل انت جاد؟! لا يمكنك المزاح مع المطوري حمد 😾🫡**")
            return
        
        await event.edit("**طالق طالق بالعشرة 😹😭💕 ܰ**")

def get_commands_list():
    """إرجاع قائمة الأوامر المتاحة"""
    return [
        "رفع مطي", "رفع كلب", "رفع حيوان", "رفع زاحف", "رفع مرتي", "رفع زوجي", 
        "رفع تاج", "رفع بقلبي", "رفع بزون", "رفع قرد", "نسبة الحب", "نسبة الانوثة",
        "نسبة الرجولة", "نسبة الغباء", "نسبة المثلية", "كت", "اوصف", "هينه", 
        "نزوج", "طلاق", "شغله"
    ]

# ===== دالة التهيئة الرئيسية =====
def init_raise_commands(userbot):
    """تهيئة ميزة أوامر الرفع والنسب (.م25)"""
    try:
        # التأكد من وجود client
        if not hasattr(userbot, 'client') or not userbot.client:
            print("❌ خطأ: لا يوجد client متاح لتهيئة أوامر الرفع")
            return None
            
        client = userbot.client
        
        # تسجيل جميع معالجات الأوامر
        setup_raise_commands(userbot)
        
        print(f"✅ تم تحميل ميزة أوامر الرفع (.م25) لـ {userbot.owner_name}")
        return True
        
    except Exception as e:
        print(f"❌ فشل في تهيئة ميزة أوامر الرفع: {e}")
        return None

def get_raise_commands():
    """إرجاع قائمة بأوامر الرفع والنسب"""
    commands = {
        "أوامر الرفع": [
            ".رفع مطي - رفع شخص بصفة مطي (بالرد)",
            ".رفع كلب - رفع شخص بصفة كلب (بالرد)",
            ".رفع حيوان - رفع شخص بصفة حيوان (بالرد)",
            ".رفع زاحف - رفع شخص بصفة زاحف (بالرد)",
            ".رفع مرتي - رفع شخص بصفة مرتك (بالرد)",
            ".رفع زوجي - رفع شخص بصفة زوجك (بالرد)",
            ".رفع تاج - رفع شخص بصفة تاج (بالرد)",
            ".رفع بقلبي - رفع شخص بقلبك (بالرد)",
            ".رفع بزون - رفع شخص بصفة بزون (بالرد)",
            ".رفع قرد - رفع شخص بصفة قرد (بالرد)"
        ],
        "أوامر النسب": [
            ".نسبة الحب - حساب نسبة الحب (بالرد)",
            ".نسبة الانوثة - حساب نسبة الانوثة (بالرد)",
            ".نسبة الرجولة - حساب نسبة الرجولة (بالرد)",
            ".نسبة الغباء - حساب نسبة الغباء (بالرد)",
            ".نسبة المثلية - حساب نسبة المثلية (بالرد)"
        ],
        "أوامر ترفيهية": [
            ".كت - كت تويت عشوائي",
            ".اوصف - وصف عشوائي (بالرد)",
            ".هينه - هينه عشوائية (بالرد)",
            ".شغله - معرفة شغل الشخص (بالرد)",
            ".نزوج - اقتراح زواج (بالرد)",
            ".طلاق - طلاق مزحي (بالرد)"
        ]
    }
    return commands