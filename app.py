# ====== 1. إعداد الفلاتر البصرية الآمنة ======
        v_filters = ["hflip"]
        speed_num = float(speed_factor)
        setpts_val = 1.0 / speed_num
        v_filters.append(f"setpts={setpts_val}*PTS")
        v_filters.append("crop=ih*9/16*0.92:ih*0.92:(iw-ow)/2:(ih-oh)/2,scale=720:1280")

        # تعديل خط الـ drawtext باش ما يبلوكيش السيرفر ف الكتابة
        if channel_name and channel_name.strip() != "":
            clean_name = channel_name.replace("'", "").replace('"', '')
            v_filters.append(f"drawtext=text='{clean_name}':x=(w-text_w)/2:y=100:fontcolor=white:fontsize=28:box=1:boxcolor=black@0.6:boxborderw=10:font='DejaVu Sans'")

        if change_clothes_color and filter_lut != "B&W Black & White":
            v_filters.append("hue=h=45:s=1.1") 

        if filter_lut == "Cinematic Warm": 
            v_filters.append("eq=gamma_r=1.2:gamma_g=1.0:gamma_b=0.8:contrast=1.1")
        elif filter_lut == "Cyberpunk Neon": 
            v_filters.append("eq=gamma_r=1.2:gamma_g=0.9:gamma_b=1.4:saturation=1.3")
        elif filter_lut == "Vintage / Old Movie": 
            v_filters.append("eq=contrast=0.9:brightness=-0.05:saturation=0.85")
        elif filter_lut == "B&W Black & White": 
            v_filters.append("colorchannelmixer=.3:.4:.3:0:.3:.4:.3")

        # ====== 2. إعداد الفلاتر الصوتية المستقرة ======
        a_filters = ["aresample=44100"]
        
        if copyright_level == "قوي جداً (Aggressive)":
            a_filters.append("flanger=delay=3:depth=60:regen=40:width=80")
            a_filters.append("vibrato=f=3:d=0.08") 
        else:
            a_filters.append("vibrato=f=2:d=0.05") 

        # حماية الـ Pitch والـ Speed باش ما يتصادمووش
        if pitch_mode == "تغليظ الصوت وتضخيمه (Deep Bass)":
            a_filters.append("asetrate=44100*0.90") 
        elif pitch_mode == "ترقيق الصوت وتصفيته (High Pitch)":
            a_filters.append("asetrate=44100*1.10")
        else:
            a_filters.append("asetrate=44100*1.02")

        # حساب السرعة الإضافية لتصحيح النبرة بلا مشاكل
        safe_speed = max(0.5, min(2.0, speed_num))
        a_filters.append(f"atempo={safe_speed}")
        a_filters.append("aresample=44100") # إعادة ضبط التردد نهائياً
        a_filters.append("bass=g=3:f=100") 
        a_filters.append("aecho=0.8:0.88:30:0.15")
