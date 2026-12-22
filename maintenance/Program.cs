using AutoMapper;
using AutoMapper.EquivalencyExpression;

var configuration = new MapperConfiguration(cfg =>
{
    cfg.AddCollectionMappers();
    cfg.CreateMap<Row, View>().EqualityComparison((row, view) => row.Id == view.Id);
});
configuration.AssertConfigurationIsValid();
var kept = new View { Id = 2, Name = "旧" };
var views = new List<View> { new() { Id = 1 }, kept };
configuration.CreateMapper().Map(new[] { new Row(2, "更新"), new Row(3, "新增") }, views);
if (views.Count != 2 || !views.Contains(kept) || kept.Name != "更新" ||
    !views.Any(v => v.Id == 3 && v.Name == "新增"))
    throw new InvalidOperationException("集合未按键保留、更新、删除或添加实例");
Console.WriteLine($"集合增删改通过 {typeof(EquivalentExpressions).Assembly.Location}");

record Row(int Id, string Name);
class View { public int Id { get; set; } public string Name { get; set; } }
