import type { Field } from "@/components/admin/fields"
import type { Row } from "@/lib/admin"
import { period } from "@/lib/dates"

export type Resource = {
  path: string
  title: string
  singular: string
  fields: Field[]
  name: (row: Row) => string
  detail: (row: Row) => string
}

const dates: Field[] = [
  { name: "start_date", label: "Start date", kind: "date", required: true },
  { name: "end_date", label: "End date", kind: "date", hint: "Leave empty if it is still going on." },
]

const description: Field = { name: "description", label: "Description", kind: "textarea", maxLength: 20000 }

const location: Field = { name: "location", label: "Location", maxLength: 120 }

export const resources: Resource[] = [
  {
    path: "projects",
    title: "Projects",
    singular: "project",
    fields: [
      { name: "title", label: "Title", required: true, maxLength: 120 },
      {
        name: "slug",
        label: "Address name",
        required: true,
        maxLength: 120,
        hint: "Lower-case letters, numbers and hyphens. Used in the page address.",
      },
      { name: "short_description", label: "Summary", required: true, maxLength: 300 },
      {
        ...description,
        hint: "Written in Markdown: headings, lists, bold, code blocks, links and images from /media/.",
      },
      { name: "live_url", label: "Live site link", kind: "url", hint: "A project needs this or a GitHub link." },
      { name: "github_url", label: "GitHub link", kind: "url" },
      { name: "tags", label: "Tags", kind: "tags", hint: "Separate with commas. Match skill names to link them." },
      { name: "image_id", label: "Image", kind: "image", preview: "image" },
    ],
    name: (row) => String(row.title),
    detail: (row) => String(row.short_description),
  },
  {
    path: "skills",
    title: "Skills",
    singular: "skill",
    fields: [{ name: "name", label: "Name", required: true, maxLength: 80 }],
    name: (row) => String(row.name),
    detail: () => "",
  },
  {
    path: "experience",
    title: "Experience",
    singular: "job",
    fields: [
      { name: "company", label: "Company", required: true, maxLength: 120 },
      { name: "role", label: "Role", required: true, maxLength: 120 },
      ...dates,
      location,
      description,
      { name: "technologies", label: "Technologies", kind: "tags", hint: "Separate with commas." },
    ],
    name: (row) => `${String(row.role)} at ${String(row.company)}`,
    detail: (row) => period(String(row.start_date), row.end_date as string | null),
  },
  {
    path: "education",
    title: "Education",
    singular: "course",
    fields: [
      { name: "school", label: "School", required: true, maxLength: 160 },
      { name: "degree", label: "Degree", required: true, maxLength: 160 },
      { name: "field_of_study", label: "Field of study", maxLength: 160 },
      ...dates,
      location,
      description,
    ],
    name: (row) => `${String(row.degree)}, ${String(row.school)}`,
    detail: (row) => period(String(row.start_date), row.end_date as string | null),
  },
]

export const siteFields: Field[] = [
  { name: "site_title", label: "Your name or site title", maxLength: 120 },
  { name: "hero_kicker", label: "Line above the headline", maxLength: 120 },
  { name: "hero_headline", label: "Headline", maxLength: 200 },
  { name: "hero_lede", label: "Introduction", kind: "textarea", maxLength: 2000 },
  { name: "hero_photo_id", label: "Photo", kind: "image", preview: "hero_photo" },
  { name: "about_md", label: "About (Markdown)", kind: "textarea", maxLength: 20000 },
  { name: "contact_email", label: "Contact email", kind: "email", maxLength: 254 },
  { name: "github_url", label: "GitHub profile link", kind: "url" },
  { name: "linkedin_url", label: "LinkedIn profile link", kind: "url" },
]
