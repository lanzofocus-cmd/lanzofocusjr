import { EmployeePage } from "@/components/employee-panels/EmployeePage";

export default async function Page(props: PageProps<"/employees/[id]">) {
  const { id } = await props.params;
  return <EmployeePage id={id} />;
}
