import { ButtonLink } from "@/components/Button";
import { CenterPanel } from "@/components/Page";

const endings = {
  submitted: {
    title: "Your response has been received",
    text: "Thank you for taking the quiz.",
  },
  expired: {
    title: "Your response has been received",
    text: "The time ran out, so the quiz ended. The answers you had chosen were saved.",
  },
  blocked: {
    title: "Your quiz has ended",
    text: "Your quiz has ended because the test rules were broken twice.",
  },
};

export function QuizEnded({ status }: { status: keyof typeof endings }) {
  const { title, text } = endings[status];
  return (
    <CenterPanel>
      <h1 className="page-title">{title}</h1>
      <p className="mt-1 mb-6 text-muted">{text}</p>
      <ButtonLink variant="secondary" to="/applications">
        My applications
      </ButtonLink>
    </CenterPanel>
  );
}
