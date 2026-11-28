import Platform from "../../components/Platform";
export default async function Page({
  params,
}: {
  params: Promise<{ route?: string[] }>;
}) {
  const p = await params;
  return <Platform page={(p.route || []).join("/")} />;
}
