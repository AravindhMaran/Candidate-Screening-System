export interface ResumeDetails {
  id: number;
  original_filename: string;
  created_at: string;
  personal_info: {
    full_name: string;
    email: string;
    phone: string;
    linkedin_url: string | null;
  };
  work_experiences: {
    job_title: string;
    company: string | null;
    start_date: string | null;
    end_date: string | null;
    is_current: boolean;
    description: string | null;
  }[];
  educations: {
    degree: string;
    institution: string | null;
    start_year: number | null;
    end_year: number | null;
    grade: string | null;
  }[];
  skills: string[];
  certificates: { name: string; issuer: string | null; year: number | null }[];
  achievements: string[];
}
