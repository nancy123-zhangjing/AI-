import streamlit as st
from openai import OpenAI
import utils
import time

# 恢复使用 DeepSeek 的 API
API_KEY = "sk-9d6b1056a2a64cbcb47025134ad2b721"  
BASE_URL = "https://api.deepseek.com" 
# 初始化客户端
client = OpenAI(api_key=API_KEY, base_url=BASE_URL)

def generate_questions(jd, resume): # 去掉了 image_base64 参数
    """调用大模型，根据JD和简历生成5道面试题"""
    
    # 强化版 Prompt：增加绝对禁止事项，强行拉回 AI 的注意力
    prompt_text = f"""
    你是一个资深且严格的HR和技术面试官。
    我将提供给你一份【岗位描述(JD)】，以及一份【候选人简历】。
    
    你的唯一任务：基于这些信息，生成 5 道深入的面试题，用来考察候选人。
    
    绝对禁止的行为（极其重要）：
    1. 绝对不要提取、重复或总结简历上的基本信息（如姓名、电话、邮箱、地址、求职意向等）当作题目！
    2. 不要输出任何多余的废话、问候语或解释。
    
    必须满足的要求：
    1. 题目必须由浅入深，针对候选人的过往经历进行深挖，考察与岗位的匹配度。
    2. 必须且只能输出 5 道题。
    3. 直接输出题目纯文本，每道题占一行，不要加序号(如1. 2.)。
    
    岗位描述：{jd}
    候选人简历文本：{resume}
    """

    response = client.chat.completions.create(
        model="deepseek-chat", # 恢复使用 deepseek-chat
        messages=[{"role": "user", "content": prompt_text}], # 直接传文本
        temperature=0.7
    )
    # 解析返回的文本，按行分割并过滤空行
    content = response.choices[0].message.content.strip()
    questions = [q.strip() for q in content.split('\n') if q.strip()]
    
    return questions[:5]

def generate_report(jd, resume, qa_records):
    """调用大模型，根据问答记录生成结构化评估报告"""
    # 将候选人的答题记录拼接成一段长文本
    qa_text = ""
    for i, record in enumerate(qa_records):
        qa_text += f"Q{i+1}: {record['question']}\n候选人回答: {record['answer']}\n耗时: {record['time_spent']}秒\n\n"

    prompt = f"""
    你是一个资深HR面试官。请根据以下信息对候选人进行评估：
    岗位JD：{jd}
    候选人简历：{resume}
    面试问答记录：
    {qa_text}

    请给出一份专业的评估报告，必须包含以下部分（使用Markdown格式）：
    1. **综合得分**（1-100分，加大字号显示）
    2. **核心优势**（基于回答分析）
    3. **薄弱环节**（基于回答及答题耗时分析，注意：单题耗时超过300秒为不熟练，少于10秒为敷衍）
    4. **录用建议**（强烈推荐/观望/淘汰，并给出简短理由）
    """
    response = client.chat.completions.create(
        model="deepseek-chat", # 恢复使用 deepseek-chat
        messages=[{"role": "user", "content": prompt}],
        temperature=0.7
    )
    return response.choices[0].message.content.strip()

#页面全局设置
st.set_page_config(page_title="AI 面试系统系统", page_icon="🤖", layout="wide")
st.title("AI 初面筛选系统")

# 导航与权限隔离
if "role" not in st.session_state:
    st.session_state.role = None

# 如果还未选择身份，则在中间显示选择界面
if st.session_state.role is None:
    st.write("<br><br>", unsafe_allow_html=True)
    col1, col2, col3 = st.columns([1, 2, 1])
    with col2:
        st.markdown("<h3 style='text-align: center;'>请选择您的身份</h3>", unsafe_allow_html=True)
        st.write("<br>", unsafe_allow_html=True)
        c1, c2 = st.columns(2)
        with c1:
            if st.button("候选人面试端", use_container_width=True):
                st.session_state.role = "候选人面试端"
                st.rerun()
        with c2:
            if st.button("HR 管理控制台", use_container_width=True):
                st.session_state.role = "HR 管理控制台"
                st.rerun()

# HR 管理控制台逻辑 
elif st.session_state.role == "HR 管理控制台":
    
    if "hr_auth" not in st.session_state:
        st.session_state.hr_auth = False
        
    if not st.session_state.hr_auth:
        admin_pwd = st.text_input("请输入管理员密码：", type="password")
        if admin_pwd == "123456":
            st.session_state.hr_auth = True
            st.rerun()
        elif admin_pwd != "":
            st.error("密码错误，无权访问！")
        else:
            st.info("请输入管理员密码以解锁后台。")
    else:
        st.success("身份验证通过")
        
        st.header("录入候选人与岗位需求")
        
        col1, col2 = st.columns(2)
        with col1:
            name = st.text_input("候选人姓名", placeholder="例如：张三")
            position = st.text_input("应聘岗位", placeholder="例如：前端开发工程师")
        with col2:
            jd = st.text_area("岗位描述 (JD)", height=120, placeholder="粘贴岗位的职责和要求...")
            # 删除了单选按钮和图片上传逻辑，只保留纯文本输入框
            resume = st.text_area("候选人简历", height=120, placeholder="粘贴候选人的纯文本简历内容...")
        
        # 生成按钮
        if st.button("生成面试题并创建邀请码", type="primary"):
            if not name or not position or not jd or not resume:
                st.warning("请填写完整所有信息！")
            else:
                with st.spinner("AI 正在分析并生成个性化面试题..."):
                    try:
                        # 调 AI 生成题目 (去掉了 img_b64 参数)
                        ai_questions = generate_questions(jd, resume)
                        
                        # 生成邀请码
                        invite_code = utils.generate_invite_code()
                        
                        # 存入 JSON 数据库
                        db = utils.load_db()
                        db[invite_code] = {
                            "candidate_name": name,
                            "position": position,
                            "jd": jd,
                            "resume": resume,
                            "questions": ai_questions,
                            "answers": [],
                            "status": "待面试",
                            "report": "",
                            "decision": "待定"
                        }
                        utils.save_db(db)
                        
                        st.success(f"创建成功！【{name}】的专属面试邀请码为：**{invite_code}**")
                        # 展示一下AI生成的题目
                        with st.expander("点击查看 AI 为该候选人生成的面试题"):
                            for i, q in enumerate(ai_questions):
                                st.write(f"**Q{i+1}:** {q}")
                    except Exception as e:
                        st.error(f"调用 AI 接口失败，请检查网络或 API Key: {e}")
        
        st.divider() # 一条分割线
        
        st.header("面试情况看板")
        # 动态读取并展示所有候选人状态
        db = utils.load_db()
        if db:
            # 将字典转换为列表，方便 Streamlit 的 dataframe 渲染
            table_data = []
            completed_candidates = {}
            for code, info in db.items():
                table_data.append({
                    "邀请码": code,
                    "候选人": info["candidate_name"],
                    "应聘岗位": info["position"],
                    "当前状态": info["status"]
                })
                if info.get("status") == "已完成":
                    # 选项的显示格式比如：张三 (邀请码: A7B9K2)
                    completed_candidates[f"{info['candidate_name']} (邀请码: {code})"] = code
            st.dataframe(table_data, use_container_width=True)
            st.subheader("候选人评估报告")
            if completed_candidates:
                # 下拉框选择候选人
                selected_option = st.selectbox("请选择要查看报告的候选人：", options=list(completed_candidates.keys()))
                selected_code = completed_candidates[selected_option]
                
                # 展示该候选人的报告
                report_content = db[selected_code].get("report", "报告为空")
                
                # 用一个面板包裹起来
                with st.container(border=True):
                    st.markdown(f"### 候选人全息档案 - {selected_option.split(' ')[0]}")
                    
                    tab_rep, tab_res, tab_qa = st.tabs(["AI 综合评估", "原始简历", "面试问答实录"])
                    
                    with tab_rep:
                        st.markdown(report_content)
                        
                    with tab_res:
                        # 展示原始简历
                        resume_content = db[selected_code].get("resume", "无简历数据")
                        st.text_area("候选人提交的简历内容：", value=resume_content, height=200, disabled=True)
                        
                    with tab_qa:
                        # 循环展示每一道题和候选人的原始回答
                        answers = db[selected_code].get("answers", [])
                        if answers:
                            for i, record in enumerate(answers):
                                st.markdown(f"**Q{i+1}: {record['question']}**")
                                # 用 info 框高亮显示用户的回答
                                st.info(f"**回答:** {record['answer']}")
                                st.caption(f"答题耗时: {record['time_spent']} 秒")
                                st.write("---") # 题目之间的分割线
                        else:
                            st.info("暂无问答记录。")
                    st.divider() # 画一条分割线
                    st.markdown("#### 面试官最终决策")
                    current_decision = db[selected_code].get("decision", "待定")
                    
                    if current_decision == "待定":
                        st.info("请综合以上 AI 报告与原始记录，给出您的决定：")
                        col_btn1, col_btn2 = st.columns(2)
                        with col_btn1:
                            if st.button("发出复试邀请", key=f"pass_{selected_code}", use_container_width=True):
                                db[selected_code]["decision"] = "通过初筛"
                                utils.save_db(db)
                                st.rerun() # 刷新页面状态
                        with col_btn2:
                            if st.button("暂不合适", key=f"fail_{selected_code}", use_container_width=True):
                                db[selected_code]["decision"] = "未通过"
                                utils.save_db(db)
                                st.rerun()
                    else:
                        # 如果 HR 已经做过决定了，就展示结果
                        if current_decision == "通过初筛":
                            st.success("您已决定：邀请该候选人进入复试。")
                        else:
                            st.error("您已决定：该候选人暂不合适。")
            else:
                st.info("目前还没有候选人完成面试，暂无报告可查看。")
        else:
            st.info("暂无录入的候选人数据，请在上方录入。")

# 候选人面试端 
elif st.session_state.role == "候选人面试端":
    st.header("候选人在线面试室")

    #初始化会话状态
    if "invite_code" not in st.session_state:
        st.session_state.invite_code = None  # 当前登录的邀请码
        st.session_state.q_index = 0         # 当前答到了第几题
        st.session_state.qa_records = []     # 存作答记录及耗时
        st.session_state.start_time = 0      # 每道题开始的时间戳

    db = utils.load_db()

    # 输入邀请码
    if st.session_state.invite_code is None:
        st.info("欢迎来到AI 面试系统！")
        code_input = st.text_input("请输入6位面试邀请码：", max_chars=6)
        
        if st.button("验证并进入面试", type="primary"):
            if code_input in db:
                status = db[code_input]["status"]
                if status == "面试中":
                    st.warning("该邀请码正在面试中，若页面卡顿请刷新，切勿多开窗口。")
                else:
                    # 验证通过，写入记忆库
                    st.session_state.invite_code = code_input
                    st.session_state.qa_records = db[code_input].get("answers", [])
                    st.session_state.start_time = time.time() # 记下第1题的开始时间
                    
                    if status == "已完成":
                        # 跳过答题，直接进入后续的结果看板页面
                        st.session_state.q_index = len(db[code_input]["questions"])
                    else:
                        st.session_state.q_index = 0
                        # 更新数据库状态为面试中，防并发
                        db[code_input]["status"] = "面试中"
                        utils.save_db(db)
                    st.rerun() # 强制刷新页面
            else:
                st.error("无效的邀请码，请检查后重新输入。")

    #核心答题区
    else:
        code = st.session_state.invite_code
        candidate_info = db[code]
        questions = candidate_info["questions"]
        total_q = len(questions)

        # 判断是否还没答完
        if st.session_state.q_index < total_q:
            current_q = questions[st.session_state.q_index]

            # 进度条
            progress = (st.session_state.q_index) / total_q
            st.progress(progress)
            st.write(f"**当前进度：第 {st.session_state.q_index + 1} / {total_q} 题**")

            # 展示题目
            st.info(f"**AI 面试官提问：**\n\n{current_q}")
            st.caption("建议本题作答时间：3-5分钟。思考充分后作答，提交后不可修改。")

            # 候选人输入框 (使用 text_area 防误触回车)
            # 动态生成 key，确保每道题的输入框是独立的
            answer_input = st.text_area("您的回答：", height=200, key=f"q_input_{st.session_state.q_index}")

            if st.button("确认提交本题回答", type="primary"):
                if len(answer_input.strip()) < 10:
                    st.warning("您的回答过短（不足10个字符），请详细展开说明以展示您的实力。")
                else:
                    # 计算耗时 (秒)
                    end_time = time.time()
                    time_spent = int(end_time - st.session_state.start_time)

                    # 把这道题的数据存入记忆库
                    st.session_state.qa_records.append({
                        "question": current_q,
                        "answer": answer_input,
                        "time_spent": time_spent
                    })

                    # 指针移到下一题，重置计时器
                    st.session_state.q_index += 1
                    st.session_state.start_time = time.time() 
                    st.rerun() # 刷新页面，展示下一题

        # 面试结束与自动判卷 / 结果看板
        else:
            if db[code]["status"] != "已完成":
                st.progress(1.0)
                st.success("面试结束！您的回答已全部记录。")
                st.balloons() 
                st.write("您可以安全关闭此页面，HR 将结合 AI 评估结果尽快与您联系。")
                
                with st.spinner("AI 面试官正在综合评估您的表现，请稍候..."):
                    try:
                        report = generate_report(
                            candidate_info["jd"],
                            candidate_info["resume"],
                            st.session_state.qa_records
                        )
                    except Exception as e:
                        report = f"AI 评估失败，请联系管理员。报错信息：{e}"
                    
                    # 保存所有结果到数据库
                    db[code]["answers"] = st.session_state.qa_records
                    db[code]["status"] = "已完成"
                    db[code]["report"] = report
                    utils.save_db(db)
                    st.rerun() # 刷新一下确保状态更新，进入下方已完成看板
            else:
                # 使用原代码中完全一致的文案展示结果
                decision = db[code].get("decision", "待定")
                
                if decision == "待定":
                    st.warning("您的面试已结束。HR 正在结合 AI 报告进行综合评估，请稍后重新登录查看结果。")
                    if st.button("刷新查看最新结果"):
                        st.rerun()
                elif decision == "通过初筛":
                    st.success("恭喜您！您已通过初面筛选，HR 将很快联系您安排复试！")
                    st.balloons() # 放气球庆祝
                elif decision == "未通过":
                    st.error("感谢您的参与。经过综合评估，您的经验与当前岗位暂不匹配。")
                    
                st.divider()
                if st.button("退出账号"):
                    st.session_state.invite_code = None
                    st.rerun()