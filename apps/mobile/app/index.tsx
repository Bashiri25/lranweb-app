import { useState } from "react";
import { Pressable, ScrollView, StyleSheet, Text, View } from "react-native";
import { SafeAreaView } from "react-native-safe-area-context";
import { Activity, Bell, CalendarDays, FolderKanban, Home, MessageCircle, Sparkles, Users, Wallet } from "lucide-react-native";
const tabs=[{id:"home",label:"خانه",icon:Home},{id:"ideas",label:"ایده‌ها",icon:Sparkles},{id:"chats",label:"گفت‌وگوها",icon:MessageCircle},{id:"projects",label:"پروژه‌ها",icon:FolderKanban},{id:"profile",label:"حساب",icon:Users}] as const;
export default function HomeScreen(){
 const [active,setActive]=useState<(typeof tabs)[number]["id"]>("home");
 const title=tabs.find(tab=>tab.id===active)?.label??"خانه";
 return <SafeAreaView style={s.safe}>
  <View style={s.header}><View><Text style={s.brand}>ایران‌وب</Text><Text style={s.muted}>فضای رشد و همکاری</Text></View><Pressable accessibilityLabel="اعلان‌ها" style={s.bell}><Bell size={20} color="#64748B"/></Pressable></View>
  <ScrollView contentContainerStyle={s.content}><Text style={s.eyebrow}>فضای کاری شما</Text><Text style={s.title}>{active==="home"?"خوش آمدید 👋":title}</Text><Text style={s.subtitle}>همه ابزارهای همکاری و مدیریت، در یک فضای یکپارچه.</Text>
   {active==="home"?<>
    <View style={s.metrics}><Metric icon={<FolderKanban size={19} color="#3462C5"/>} label="پروژه‌های فعال"/><Metric icon={<MessageCircle size={19} color="#7655C8"/>} label="گفت‌وگوهای جدید"/><Metric icon={<Activity size={19} color="#B7791F"/>} label="وظایف در جریان"/><Metric icon={<Wallet size={19} color="#228553"/>} label="وضعیت مالی"/></View>
    <View style={s.panel}><Text style={s.panelTitle}>شروع سریع</Text><Quick icon={<Sparkles size={19} color="#7655C8"/>} title="بررسی ایده‌ها" subtitle="ایده‌های تازه و فرصت‌های همکاری"/><Quick icon={<Users size={19} color="#3462C5"/>} title="پیوستن به شبکه" subtitle="ارتباط با اعضا و گروه‌ها"/><Quick icon={<CalendarDays size={19} color="#228553"/>} title="برنامه‌ریزی جلسات" subtitle="مدیریت قرارها و رویدادها"/></View>
    <View style={s.privacy}><Text style={s.privacyText}>دسترسی به اطلاعات خصوصی فقط بر اساس مجوز حساب شما انجام می‌شود.</Text></View>
   </>:<View style={s.panel}><Text style={s.panelTitle}>{title}</Text><Text style={s.subtitle}>این بخش در مرحله بعد به API اصلی متصل و تکمیل می‌شود.</Text></View>}
  </ScrollView>
  <View style={s.tabBar}>{tabs.map(({id,label,icon:Icon})=><Pressable key={id} onPress={()=>setActive(id)} style={s.tab} accessibilityRole="button" accessibilityState={{selected:active===id}}><Icon size={20} color={active===id?"#2454C6":"#8995A8"}/><Text style={[s.tabLabel,active===id&&s.tabActive]}>{label}</Text></Pressable>)}</View>
 </SafeAreaView>;
}
function Metric({icon,label}:{icon:React.ReactNode;label:string}){return <View style={s.metric}>{icon}<Text style={s.metricLabel}>{label}</Text><Text style={s.metricValue}>—</Text></View>}
function Quick({icon,title,subtitle}:{icon:React.ReactNode;title:string;subtitle:string}){return <View style={s.quick}><View style={s.quickIcon}>{icon}</View><View style={s.quickText}><Text style={s.quickTitle}>{title}</Text><Text style={s.quickSubtitle}>{subtitle}</Text></View><Text style={s.arrow}>←</Text></View>}
const s=StyleSheet.create({
 safe:{flex:1,backgroundColor:"#F5F7FB"},header:{paddingHorizontal:20,paddingVertical:13,flexDirection:"row-reverse",justifyContent:"space-between",alignItems:"center",backgroundColor:"#FFFFFF",borderBottomWidth:1,borderBottomColor:"#E7EBF2"},
 brand:{fontSize:17,fontWeight:"700",color:"#172554",textAlign:"right"},muted:{fontSize:11,color:"#718096",marginTop:3,textAlign:"right"},bell:{width:40,height:40,borderRadius:12,backgroundColor:"#F8FAFC",alignItems:"center",justifyContent:"center"},
 content:{padding:18,paddingBottom:28},eyebrow:{fontSize:11,color:"#718096",textAlign:"right",marginTop:7},title:{fontSize:24,fontWeight:"700",color:"#172033",textAlign:"right",marginTop:8},subtitle:{fontSize:12,lineHeight:23,color:"#718096",textAlign:"right",marginTop:7},
 metrics:{flexDirection:"row-reverse",flexWrap:"wrap",gap:10,marginTop:23},metric:{width:"48%",flexGrow:1,minHeight:112,padding:13,backgroundColor:"#FFFFFF",borderWidth:1,borderColor:"#E7EBF2",borderRadius:14,alignItems:"flex-end",justifyContent:"space-between"},metricLabel:{fontSize:11,color:"#718096",textAlign:"right"},metricValue:{fontSize:21,fontWeight:"700",color:"#172033"},
 panel:{backgroundColor:"#FFFFFF",borderWidth:1,borderColor:"#E7EBF2",borderRadius:15,padding:16,marginTop:17},panelTitle:{fontSize:14,fontWeight:"700",color:"#172033",textAlign:"right",marginBottom:9},
 quick:{flexDirection:"row-reverse",alignItems:"center",gap:11,paddingVertical:13,borderTopWidth:1,borderTopColor:"#EEF1F5"},quickIcon:{width:38,height:38,borderRadius:11,backgroundColor:"#F1F4FF",alignItems:"center",justifyContent:"center"},quickText:{flex:1},quickTitle:{fontSize:12,fontWeight:"600",color:"#172033",textAlign:"right"},quickSubtitle:{fontSize:10,color:"#718096",textAlign:"right",marginTop:4},arrow:{fontSize:17,color:"#8B9AB0"},
 privacy:{marginTop:15,padding:13,borderRadius:12,backgroundColor:"#EEF5FF"},privacyText:{fontSize:10,lineHeight:20,color:"#49658E",textAlign:"right"},
 tabBar:{flexDirection:"row-reverse",backgroundColor:"#FFFFFF",borderTopWidth:1,borderTopColor:"#E7EBF2",paddingTop:9,paddingBottom:7,justifyContent:"space-around"},tab:{flex:1,alignItems:"center",gap:4},tabLabel:{fontSize:9,color:"#8995A8"},tabActive:{color:"#2454C6",fontWeight:"700"}
});
