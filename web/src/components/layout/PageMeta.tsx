type Props = { title: string; description: string; path: string; type?: "website" | "article"; image?: string }

export function PageMeta({ title, description, path, type = "website", image }: Props) {
  const origin = window.location.origin
  return (
    <>
      {description && <meta name="description" content={description} />}
      {description && <meta property="og:description" content={description} />}
      <meta property="og:title" content={title} />
      <meta property="og:type" content={type} />
      <meta property="og:url" content={`${origin}${path}`} />
      {image && <meta property="og:image" content={`${origin}${image}`} />}
      <link rel="canonical" href={`${origin}${path}`} />
    </>
  )
}
