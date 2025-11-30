from django.http import JsonResponse
from django.shortcuts import render, redirect, get_object_or_404
from langchain_core.prompts import ChatPromptTemplate
from langchain_openai import ChatOpenAI

from .models import StudyMaterial, Question
from .utils.text_extractor import extract_text_from_file
from .utils.rag_pipeline import generate_questions
from .utils.vector_store import build_or_load_vectorstore


def upload_view(request):
    if request.method == "POST":
        uploaded_file = request.FILES["file"]

        # Save the uploaded file
        material = StudyMaterial.objects.create(title=uploaded_file.name, file=uploaded_file)

        # Optional: build FAISS index now for faster quiz/chat later
        text = extract_text_from_file(uploaded_file)
        build_or_load_vectorstore(material.id, text)

        return render(request, "quiz/upload_success.html", {"material": material})

    return render(request, "quiz/upload.html")

def quiz_select_view(request):
    materials = StudyMaterial.objects.all()  # filter by user if needed

    if request.method == "POST":
        material_id = int(request.POST.get("material_id"))
        topic = request.POST.get("topic", "").strip()
        request.session["quiz_material_id"] = material_id
        request.session["quiz_topic"] = topic
        return redirect("quiz", material_id=material_id)

    return render(request, "quiz/quiz_select.html", {"materials": materials})

def quiz_view(request, material_id):
    material = get_object_or_404(StudyMaterial, id=material_id)
    topic = request.session.get("quiz_topic", None)

    # Only generate questions if not already generated
    if not material.questions.exists():
        text = extract_text_from_file(material.file)
        questions = generate_questions(text, material.id, topic=topic)
        for q in questions:
            Question.objects.create(
                material=material,
                question_text=q["question"],
                choice_a=q["options"]["A"],
                choice_b=q["options"]["B"],
                choice_c=q["options"]["C"],
                choice_d=q["options"]["D"],
                correct_choice=q["answer"]
            )

    questions = material.questions.all()

    if request.method == "POST":
        score = 0
        results = []

        for i, q in enumerate(questions):
            user_answer = request.POST.get(f"q{i}")
            correct = q.correct_choice

            choices = {"A": q.choice_a, "B": q.choice_b, "C": q.choice_c, "D": q.choice_d}
            user_answer_text = choices.get(user_answer, "No answer")
            correct_answer_text = choices.get(correct, "Unknown")

            results.append({
                "question": q.question_text,
                "user_answer": user_answer_text,
                "correct_answer": correct_answer_text,
                "is_correct": user_answer == correct,
            })

            if user_answer == correct:
                score += 1

        return render(request, "quiz/results.html", {
            "results": results,
            "score": score,
            "total": len(questions),
        })

    return render(request, "quiz/quiz.html", {"questions": questions, "material": material})

def chat_list_view(request):
    materials = StudyMaterial.objects.all()
    return render(request, "quiz/chat_list.html", {"materials": materials})

def chat_view(request, material_id):
    material = get_object_or_404(StudyMaterial, id=material_id)

    if request.method == "POST":
        question = request.POST.get("message", "")
        text = extract_text_from_file(material.file)
        vectorstore = build_or_load_vectorstore(material.id, text)
        retriever = vectorstore.as_retriever(search_kwargs={"k": 3})
        docs = retriever.invoke(question)
        context = "\n\n".join([d.page_content for d in docs])

        model = ChatOpenAI(model="gpt-4-turbo", temperature=0.3)
        prompt = ChatPromptTemplate.from_template("""
        You are a helpful tutor. Use the context below to answer the student's question accurately.
        If unsure, say you don't know.

        Context:
        {context}

        Question:
        {question}
        """)

        chain = prompt | model
        answer = chain.invoke({"context": context, "question": question})
        return JsonResponse({"response": str(answer.content)})

    return render(request, "quiz/chat.html", {"material": material})