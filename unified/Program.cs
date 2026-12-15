using AutoMapper;
using AutoMapper.EquivalencyExpression;
using Microsoft.Extensions.Logging.Abstractions;
using System.Runtime.Loader;
using System.Security.Cryptography;

var config = new MapperConfiguration(cfg =>
{
    cfg.AddCollectionMappers();
    cfg.CreateMap<Row, View>().EqualityComparison((row, view) => row.Id == view.Id);
}, NullLoggerFactory.Instance);
config.AssertConfigurationIsValid();
var kept = new View { Id = 2, Name = "旧" };
var views = new List<View> { new() { Id = 1 }, kept };
var rows = new[] { new Row(2, "改"), new Row(3, "增") };
var result = config.CreateMapper().Map(rows, views);
if (result != views || views.Count != 2 || views.Single(x => x.Id == 2) != kept ||
    kept.Name != "改" || views.Single(x => x.Id == 3).Name != "增")
    throw new Exception("集合更新未保留目标实例或按键增删改不符");
var loaded = AssemblyLoadContext.All.SelectMany(c => c.Assemblies).ToArray();
foreach (var (name, expected) in new[] { ("AutoMapper", args[0]), ("AutoMapper.Collection", args[1]) })
{
    var assembly = loaded.Single(a => a.GetName().Name == name);
    var hash = Convert.ToHexString(SHA256.HashData(File.ReadAllBytes(assembly.Location)));
    Console.WriteLine($"{assembly.FullName} {assembly.Location} {hash}");
    if (!string.Equals(expected, hash, StringComparison.OrdinalIgnoreCase))
        throw new Exception($"程序集与核准内容不符 {assembly.Location}");
}
Console.WriteLine("集合按键增删改和实例保留通过");

record Row(int Id, string Name);
class View { public int Id { get; set; } public string Name { get; set; } }
